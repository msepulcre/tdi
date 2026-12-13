"""ARQ: decisiones observables, presupuesto de intentos y contabilidad temporal."""
from dataclasses import replace
import csv
import json
from pathlib import Path
import numpy as np
import pytest
import tdi.final_project.simulation as engine
from tdi.final_project.config import LinkConfig
from tdi.final_project.channel import FIRChannel
from tdi.final_project.frames import bytes_to_bits,encode_frame
from tdi.final_project.sources import Source,text_source
from tdi.final_project.reporting import save_experiment,load_experiment


def crc_faults(monkeypatch, fail_calls=None):
    """Inyecta un bit erróneo de CRC tras decodificar; conserva el payload."""
    real_decode = engine.decode_channel
    calls = []
    def decode(bits,length,config):
        result = real_decode(bits,length,config).copy()
        calls.append(len(calls)+1)
        if fail_calls is None or calls[-1] in fail_calls:
            result[-1] ^= 1
        return result
    monkeypatch.setattr(engine,'decode_channel',decode)
    return calls


def reliable(**kwargs):
    return LinkConfig(delivery_mode='reliable',noise_enabled=False,**kwargs)


@pytest.mark.parametrize('compression',['none','huffman','arithmetic','lz77'])
@pytest.mark.parametrize('coding',['none','hamming','convolutional'])
@pytest.mark.parametrize('modulation',['BPSK','QPSK','16-QAM'])
def test_noiseless_delivery_no_retry_and_control_cost(compression,coding,modulation):
    config = reliable(compression=compression,coding=coding,modulation=modulation)
    source = text_source('Prueba ARQ.')
    result = engine.simulate(source,config)
    assert result.reconstructed==source.data
    assert result.metrics['exact_reconstruction']
    assert result.metrics['transmission_attempts']==1
    assert result.metrics['ack_messages']==1
    assert result.metrics['nack_messages']==0
    assert result.metrics['retransmissions']==0
    assert result.metrics['feedback_channel_uses']==config.feedback_symbols
    assert result.metrics['turnaround_channel_uses']==config.turnaround_symbols
    assert result.metrics['channel_uses']==sum(c['channel_uses'] for c in result.chunks)+48
    assert result.metrics['goodput_exact_blocks_bits_per_use']==pytest.approx(
        8*len(source.data)/result.metrics['channel_uses'])


def test_crc_failure_retries_even_when_payload_is_exact(monkeypatch):
    crc_faults(monkeypatch,{1})
    source = text_source('Un solo paquete.')
    result = engine.simulate(source,reliable())
    first,second = result.attempts
    assert first['payload_exact'] and not first['crc_ok']
    assert not first['receiver_accepted'] and first['feedback']=='NACK'
    assert second['feedback']=='ACK'
    assert result.metrics['retransmissions']==1
    assert result.metrics['first_attempt_packet_error_rate']==1
    assert result.metrics['packet_error_rate']==0
    assert result.reconstructed==source.data


@pytest.mark.parametrize('retries',[0,1,3])
def test_exhaustion_is_an_erasure_even_for_zero_payload(monkeypatch,retries):
    calls = crc_faults(monkeypatch)
    source = Source(bytes(16),'binary')
    result = engine.simulate(source,reliable(max_retransmissions=retries))
    assert len(calls)==retries+1
    assert result.metrics['retransmissions']==retries
    assert result.metrics['exhausted_packets']==1
    assert result.metrics['nack_messages']==retries+1
    assert not np.any(result.valid_bytes)
    assert result.metrics['exact_reconstruction'] is False
    assert result.metrics['goodput_exact_blocks_bits_per_use']==0
    assert result.packets[0]['decodable'] and not result.packets[0]['delivered']


def test_visual_mode_keeps_damaged_data_and_has_no_return_cost(monkeypatch):
    crc_faults(monkeypatch)
    source = text_source('Visible sin ACK.')
    config = LinkConfig(noise_enabled=False,max_retransmissions=10)
    result = engine.simulate(source,config)
    assert len(result.attempts)==1
    assert result.reconstructed==source.data
    assert result.metrics['exact_reconstruction']
    assert not result.attempts[0]['receiver_accepted']
    assert result.metrics['feedback_channel_uses']==result.metrics['turnaround_channel_uses']==0
    assert result.metrics['channel_uses']==sum(c['channel_uses'] for c in result.chunks)


def test_receiver_does_not_consult_original_to_detect_silent_corruption(monkeypatch):
    source = text_source('abcabcabcabc')
    alternative = b'xyzxyzxyzxyz'
    def valid_alternative(bits,length,config):
        return bytes_to_bits(encode_frame(alternative,'none'))
    monkeypatch.setattr(engine,'decode_channel',valid_alternative)
    result = engine.simulate(source,reliable(compression='none'))
    assert result.reconstructed==alternative
    assert result.attempts[0]['receiver_accepted']
    assert len(result.attempts)==1  # ACK se decide antes de calcular exactitud.
    assert result.metrics['accepted_corrupt_packets']==1
    assert not result.metrics['exact_reconstruction']


def test_undecodable_and_diverged_attempts_are_not_acknowledged(monkeypatch):
    real_receive = engine.receive_chunk
    def diverged(*args,**kwargs):
        result = real_receive(*args,**kwargs)
        result['diverged'] = True
        return result
    monkeypatch.setattr(engine,'receive_chunk',diverged)
    result = engine.simulate(text_source('No entregar.'),reliable(max_retransmissions=1))
    assert all(a['crc_ok'] and not a['receiver_accepted'] for a in result.attempts)
    assert result.metrics['exhausted_packets']==1
    assert not np.any(result.valid_bytes)


def test_packet_totals_do_not_duplicate_source_on_retry(monkeypatch):
    crc_faults(monkeypatch,{1})
    source = Source(b'abcdefghijklmnop'*2,'binary')
    result = engine.simulate(source,reliable(source_block_bytes=16))
    assert [(a['packet'],a['attempt']) for a in result.attempts]==[(0,1),(0,2),(1,1)]
    metrics = result.metrics
    assert metrics['source_bytes']==32
    assert metrics['accepted_packets']==metrics['delivered_packets']==2
    assert sum(p['source_bytes'] for p in result.packets)==32
    assert metrics['wire_bits_including_metadata']==sum(a['wire_bits'] for a in result.attempts)
    assert metrics['wire_bits_first_transmission']==sum(a['wire_bits'] for a in result.attempts if a['attempt']==1)
    assert metrics['net_source_ratio']==metrics['wire_bits_first_transmission']/256
    assert metrics['channel_uses']==sum(a['channel_uses'] for a in result.attempts)
    assert metrics['channel_uses']==sum(p['latency_symbols'] for p in result.packets)
    assert metrics['channel_uses']==(metrics['forward_channel_uses']+
        metrics['feedback_channel_uses']+metrics['turnaround_channel_uses'])
    assert metrics['goodput_exact_blocks_bits_per_use']==pytest.approx(256/metrics['channel_uses'])


def test_channel_noise_and_clock_are_not_reset_on_retry(monkeypatch):
    crc_faults(monkeypatch,{1})
    instances = []
    class ObservedChannel(FIRChannel):
        def __init__(self,config):
            super().__init__(config)
            instances.append(self)
    monkeypatch.setattr(engine,'FIRChannel',ObservedChannel)
    cfg = LinkConfig(delivery_mode='reliable',esn0_db=50.,channel='known_flat',taps=((1.,0.),))
    result = engine.simulate(text_source('abcabc'),cfg)
    first,second = result.attempts
    assert len(instances)==1
    assert second['clock_start']==first['clock_end']
    assert first['clock_end']-first['clock_forward_end']==48
    assert instances[0].clock==result.metrics['channel_uses']
    n = len(result.constellation)//2
    assert np.array_equal(result.constellation[:n,0],result.constellation[n:,0])
    assert not np.array_equal(result.constellation[:n,1],result.constellation[n:,1])


@pytest.mark.parametrize('periods',[0,1,2,100])
def test_advance_preserves_silent_channel_memory_and_time(periods):
    cfg = LinkConfig(noise_enabled=False,channel='hidden_slow')
    a,b = FIRChannel(cfg),FIRChannel(cfg)
    a.transmit([1,1j,1])
    b.transmit([1,1j,1])
    a.advance(periods)
    b.transmit(np.zeros(periods))
    assert a.clock==b.clock
    assert np.allclose(a.transmit([1,-1j]),b.transmit([1,-1j]))


def test_reliable_runs_reproduce_attempts_and_damage():
    cfg = LinkConfig(delivery_mode='reliable',coding='none',esn0_db=6.,source_block_bytes=32)
    a = engine.simulate(text_source('abcabc '*9),cfg)
    b = engine.simulate(text_source('abcabc '*9),cfg)
    assert a.attempts==b.attempts
    assert a.metrics['retransmissions']>0
    assert a.reconstructed==b.reconstructed
    assert np.array_equal(a.constellation,b.constellation)


def test_saved_attempts_match_metrics_and_legacy_config_loads(tmp_path,monkeypatch):
    crc_faults(monkeypatch,{1})
    cfg = reliable()
    result = engine.simulate(text_source('Guardar ARQ.'),cfg)
    folder = save_experiment(result,tmp_path,'ARQ')
    with (folder/'intentos.csv').open(encoding='utf-8-sig',newline='') as file:
        rows = list(csv.DictReader(file))
    assert [r['feedback'] for r in rows]==['NACK','ACK']
    assert sum(int(r['channel_uses']) for r in rows)==result.metrics['channel_uses']
    assert (folder/'entrega.pdf').exists()
    data,loaded = load_experiment(folder)
    assert loaded==cfg
    envelope = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))
    envelope['schema'] = 1
    for key in ('delivery_mode','max_retransmissions','feedback_symbols','turnaround_symbols'):
        del envelope['config'][key]
    (folder/'configuracion.json').write_text(json.dumps(envelope),encoding='utf-8')
    _,legacy = load_experiment(folder)
    assert legacy.delivery_mode=='visualize'


@pytest.mark.parametrize('key,value',[('delivery_mode','unknown'),('max_retransmissions',-1),
    ('max_retransmissions',True),('max_retransmissions',11),('feedback_symbols',0),
    ('turnaround_symbols',-1)])
def test_invalid_reliability_parameters(key,value):
    with pytest.raises(ValueError):
        replace(LinkConfig(),**{key:value}).validate()


def test_gui_reliable_delivery_controls_save_and_reload(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    assert not at.exception
    at.selectbox(key='cfg_delivery_mode').select('reliable').run()
    at.number_input(key='cfg_max_retransmissions').set_value(3)
    at.number_input(key='cfg_feedback_symbols').set_value(24)
    at.number_input(key='cfg_turnaround_symbols').set_value(40)
    at.checkbox(key='cfg_noise_enabled').uncheck()
    next(b for b in at.button if b.label=='Simular una vez').click().run()
    assert not at.exception
    result = at.session_state['result']
    assert result.config.delivery_mode=='reliable'
    assert result.config.max_retransmissions==3
    assert result.metrics['ack_messages']==result.metrics['packets']
    assert result.metrics['feedback_channel_uses']==24*result.metrics['packets']
    assert any(m.label=='Retransmisiones' for m in at.metric)
    next(w for w in at.text_input if w.label=='Nombre del ensayo').set_value('Ensayo de prueba')
    next(b for b in at.button if b.label=='Guardar última simulación').click().run()
    assert not at.exception
    path = at.session_state['saved_choice']
    assert (path/'intentos.csv').exists()
    next(b for b in at.button if b.label=='Cargar fuente y configuración').click().run()
    assert not at.exception
    assert at.selectbox(key='cfg_delivery_mode').value=='reliable'
    assert at.number_input(key='cfg_feedback_symbols').value==24
