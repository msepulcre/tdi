"""Pruebas del enlace: energía, ruido, estado, codecs, exportación y GUI."""
from dataclasses import replace
from math import erfc,sqrt
import json
from pathlib import Path
import numpy as np
import pytest
from tdi.source_coding.lz77 import lz77_encode,lz77_decode
from tdi.final_project.config import LinkConfig
from tdi.final_project.modulation import constellation,modulate,demodulate
from tdi.final_project.frames import encode_frame,decode_frame
from tdi.final_project.channel import FIRChannel
from tdi.final_project.simulation import simulate
from tdi.final_project.sources import text_source,image_source,demo_text
from tdi.final_project.reporting import save_experiment,load_experiment,list_experiments
from tdi.final_project.receiver import receive_chunk
from tdi.channel_equalization import fit_ls,wiener,adapt,decide,mlse


@pytest.mark.parametrize('name',['BPSK','QPSK','16-QAM'])
def test_constellation_unit_energy_and_all_labels(name):
    points,labels = constellation(name)
    assert np.mean(abs(points)**2) == pytest.approx(1)
    mapped,pad = modulate(labels.ravel(),name)
    assert pad==0
    assert np.allclose(mapped,points)
    assert np.array_equal(demodulate(points,name),labels.ravel())
    distances = abs(points[:,None]-points[None,:])
    positive = distances[distances>0]
    neighbours = np.isclose(distances,positive.min())
    for i,j in zip(*np.where(neighbours)):
        assert np.count_nonzero(labels[i]!=labels[j])==1


def test_complex_noise_and_bpsk_theoretical_ber():
    cfg = LinkConfig(channel='known_flat',taps=((1.,0.),),esn0_db=2.)
    rng = np.random.default_rng(550)
    bits = rng.integers(0,2,200000,dtype=np.uint8)
    x,_ = modulate(bits,'BPSK')
    received = FIRChannel(cfg).transmit(x)
    noise = received-x
    n0 = 10**(-cfg.esn0_db/10)
    assert np.mean(abs(noise)**2)==pytest.approx(n0,rel=.015)
    assert np.var(noise.real)==pytest.approx(n0/2,rel=.02)
    actual = np.mean(demodulate(received,'BPSK')!=bits)
    theory = .5*erfc(sqrt(10**(cfg.esn0_db/10)))
    assert actual==pytest.approx(theory,abs=.0015)


@pytest.mark.parametrize('scenario',['known_multipath','hidden_fixed','hidden_slow','hidden_switch',
                                     'hidden_case_a','hidden_case_b','hidden_case_c'])
def test_channel_clock_and_memory_independent_of_call_partition(scenario):
    cfg = LinkConfig(channel=scenario,noise_enabled=False)
    x = np.random.default_rng(551).normal(size=5000).astype(complex)
    whole = FIRChannel(cfg).transmit(x)
    channel = FIRChannel(cfg)
    split = np.r_[channel.transmit(x[:12]),channel.transmit(x[12:4090]),channel.transmit(x[4090:])]
    assert np.allclose(split,whole)
    assert channel.clock==5000


@pytest.mark.parametrize(('scenario','period','length','active','varies'),[
    ('hidden_case_a',250.,6,6,False),('hidden_case_c',250.,5,5,False),
    ('hidden_case_b',1000.,4,4,True),('hidden_case_b',500.,6,5,True),
    ('hidden_case_b',250.,11,6,True),
])
def test_case_channels_keep_realization_out_of_metadata(scenario,period,length,active,varies):
    cfg = LinkConfig(channel=scenario,symbol_period_ns=period,seed=101,noise_enabled=False)
    channel = FIRChannel(cfg)
    impulse = np.r_[1.,np.zeros(31)]
    first = channel.transmit(impulse)
    channel.advance(5000)
    second = channel.transmit(impulse)
    assert np.count_nonzero(first)==active
    assert len(channel.h)==length
    assert bool(not np.allclose(first,second))==varies
    assert set(channel.public_metadata())=={'visibility','note'}


def test_case_a_resamples_fixed_delays_and_scales_noise():
    reference = LinkConfig(channel='reference_case_a',esn0_db=10.)
    at_four = FIRChannel(reference)
    np.testing.assert_allclose(at_four.h,[.96+.05j,.32-.12j,-.19+.17j,.15+.04j])
    at_one = FIRChannel(replace(reference,symbol_period_ns=1000.))
    np.testing.assert_allclose(at_one.h,[sum(at_four.h[:2]),sum(at_four.h[2:])])
    assert at_one.noise_power==pytest.approx(at_four.noise_power/4)
    hidden = replace(reference,channel='hidden_case_a')
    assert len(FIRChannel(hidden).h)==6
    assert len(FIRChannel(replace(hidden,symbol_period_ns=200.)).h)==7


def test_complex_ls_and_wiener_conjugations():
    U = np.array([[1+1j,2],[3j,1-1j],[2,1j]])
    g = np.array([.3+.2j,-.4+.1j])
    assert np.allclose(fit_ls(U,U@g),g)
    actual,_,_ = wiener([1+2j],1,0,.4)
    assert actual[0]==pytest.approx((1-2j)/5.4)
    fitted,errors,_,_ = adapt([[1+2j]],[3+1j],.1)
    assert fitted[0]==pytest.approx(.1*(1-2j)*(3+1j))
    assert errors[0]==3+1j


def test_original_bpsk_decisors_reject_complex_instead_of_discarding_q():
    with pytest.raises(ValueError):
        decide([1+1j])
    with pytest.raises(ValueError):
        mlse([1+1j],.5)


@pytest.mark.parametrize('data',[b'',b'abc',b'a'*100,b'abcd'*100,bytes(range(256))])
def test_lz77_round_trip(data):
    assert lz77_decode(lz77_encode(data),max_output=max(1,len(data)))==data


@pytest.mark.parametrize('bad',[b'\x02',b'\x00',b'\x01\x00\x01\x00\x04'])
def test_lz77_malformed(bad):
    with pytest.raises(ValueError):
        lz77_decode(bad)


def test_lz77_known_tokens_and_overlapping_copy():
    literal = b'\x00a\x00b\x00c'
    reference = b'\x01\x00\x03\x00\x06'
    assert lz77_decode(literal+reference)==b'abcabcabc'
    assert lz77_encode(b'abcabcabc',3)==literal+reference


@pytest.mark.parametrize('method',['direct','ls','lms','nlms','wiener_oracle'])
def test_receiver_training_does_not_depend_on_payload(method):
    cfg = LinkConfig(equalizer=method,noise_enabled=False,delay=2)
    a = receive_chunk(FIRChannel(cfg),np.ones(50,complex),cfg,np.random.default_rng(99))
    b = receive_chunk(FIRChannel(cfg),np.full(50,1j),cfg,np.random.default_rng(99))
    assert np.array_equal(a['weights'],b['weights'])
    assert np.array_equal(a['pilot_errors'],b['pilot_errors'])
    assert np.all(np.isfinite(a['equalized']))


@pytest.mark.parametrize('codec',['none','huffman','arithmetic','lz77'])
def test_frames_round_trip_and_crc_detection(codec):
    data = b'abba cabba! '*4
    frame = encode_frame(data,codec)
    assert decode_frame(frame,128)==(data,True)
    corrupt = bytearray(frame)
    corrupt[-1] ^= 1
    assert decode_frame(bytes(corrupt),128)==(data,False)
    assert decode_frame(frame[:5],128)==(None,False)


@pytest.mark.parametrize('codec',['none','huffman','arithmetic','lz77'])
@pytest.mark.parametrize('coding',['none','hamming','convolutional'])
@pytest.mark.parametrize('modulation',['BPSK','QPSK','16-QAM'])
def test_full_chain_noiseless(codec,coding,modulation):
    config = LinkConfig(compression=codec,coding=coding,modulation=modulation,
                        source_block_bytes=32,noise_enabled=False)
    source = text_source('En un lugar de la Mancha. abcabcabcabc!')
    result = simulate(source,config)
    assert result.reconstructed==source.data
    assert np.all(result.valid_bytes)
    assert result.metrics['exact_reconstruction']
    assert result.metrics['errors_after_fec']==0
    assert result.metrics['channel_uses']==sum(c['channel_uses'] for c in result.chunks)
    assert result.metrics['pilot_symbols']>0


def test_noise_damage_and_erasures_are_counted():
    cfg = LinkConfig(coding='none',esn0_db=-8.,modulation='16-QAM',compression='none')
    result = simulate(demo_text(),cfg)
    assert not result.metrics['exact_reconstruction']
    assert result.metrics['ber_after_fec']>.05
    assert result.metrics['byte_error_or_erasure_rate']>.1
    assert result.metrics['goodput_exact_blocks_bits_per_use']==0


def test_reproducibility_and_different_seed():
    cfg = LinkConfig(coding='none',esn0_db=5.)
    a,b = simulate(demo_text(),cfg),simulate(demo_text(),cfg)
    assert a.reconstructed==b.reconstructed
    assert np.array_equal(a.constellation,b.constellation)
    c = simulate(demo_text(),replace(cfg,seed=123))
    assert not np.array_equal(a.constellation,c.constellation)


def test_image_export_reload_and_no_overwrite(tmp_path):
    source = image_source(np.arange(64,dtype=np.uint8).reshape(8,8))
    result = simulate(source,LinkConfig(noise_enabled=False,compression='lz77'))
    first = save_experiment(result,tmp_path,'../../imagen')
    second = save_experiment(result,tmp_path,'../../imagen')
    assert first!=second and first.parent==tmp_path
    data,config = load_experiment(first)
    assert data==source
    assert config==result.config
    assert len(list_experiments(tmp_path))==2
    assert (first/'imagen.pdf').exists()
    assert (first/'constelacion.csv').exists()
    assert not (first/'codigo').exists()
    assert not list(first.rglob('*.py'))
    assert 'git_commit' in json.loads((first/'entorno.json').read_text(encoding='utf-8'))
    html = (first/'resultados.html').read_text(encoding='utf-8')
    assert all(f'src="{name}.png"' in html for name in ('original','recibida','imagen','amplitud'))
    assert json.loads((first/'metricas.json').read_text(encoding='utf-8'))['exact_reconstruction']
    (first/'fuente.bin').write_bytes(b'changed')
    with pytest.raises(ValueError,match='huella'):
        load_experiment(first)


def test_hidden_oracle_rejected_and_bad_config():
    with pytest.raises(ValueError):
        LinkConfig(channel='hidden_fixed',equalizer='wiener_oracle').validate()
    with pytest.raises(ValueError):
        LinkConfig.from_dict({'unexpected':True})


def test_gui_transmit_does_not_run_on_control_changes(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    assert not at.exception
    base = tmp_path/'ensayos'
    assert not base.exists()
    at.text_input(key='simulation_name').set_value('Simulación de prueba')
    at.button(key='run').click().run()
    assert not at.exception
    folder = at.session_state['result_folder']
    assert folder.parent==base
    at.session_state['section']='Configuración del sistema'
    at.run()
    at.selectbox(key='cfg_modulation').select('16-QAM').run()
    assert not at.exception
    assert list(base.iterdir())==[folder]
    assert json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))['config']['modulation']=='QPSK'
