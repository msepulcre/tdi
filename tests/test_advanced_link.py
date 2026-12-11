"""Referencias independientes para LLR, SECDED, perfiles y calibración."""
from dataclasses import replace
import itertools
import numpy as np
import pytest
from tdi.channel_coding.secded import secded_encode,secded_decode
from tdi.channel_coding.convolutional import convolutional_encode,convolutional_decode,convolutional_decode_llr
from tdi.final_project.config import LinkConfig
from tdi.final_project.modulation import bit_llr,constellation,interleaver_permutation
from tdi.final_project.channel import FIRChannel
from tdi.final_project.profiles import profile_paths
from tdi.final_project.receiver import receive_chunk,fit_channel
from tdi.final_project.sources import text_source
from tdi.final_project.simulation import simulate


def test_llr_matches_bpsk_analytic_likelihood_and_rotation():
    z = np.array([-.3+.1j,.4-.2j])
    assert np.allclose(bit_llr(z,'BPSK',.8),4*z.real/.8)
    gain = .7+.4j
    assert np.allclose(bit_llr(z,'BPSK',.8,gain),4*(gain.conjugate()*z).real/.8)


def test_qpsk_llr_and_qam_direct_probability_sums():
    z = np.array([.15+.2j,-.2+.1j])
    assert np.allclose(bit_llr(z,'QPSK',.7),2*np.sqrt(2)*np.column_stack([z.real,z.imag]).ravel()/.7)
    points,labels = constellation('16-QAM')
    expected = []
    for sample in z:
        probabilities = np.exp(-abs(sample-points)**2/.7)
        for column in labels.T:
            expected.append(np.log(probabilities[column==1].sum()/probabilities[column==0].sum()))
    assert np.allclose(bit_llr(z,'16-QAM',.7),expected)


def test_llr_decoder_matches_enumeration_with_noise():
    g = ('111','101')
    candidates = np.array(list(itertools.product([0,1],repeat=7)))
    words = np.array([convolutional_encode(c,g) for c in candidates],dtype=float)
    rng = np.random.default_rng(802)
    for _ in range(25):
        llr = rng.normal(size=14)
        expected = candidates[np.argmax((2*words-1)@llr),0]
        assert convolutional_decode_llr(llr,g,7)[0]==expected


def test_soft_decision_improves_noisy_reference_bpsk():
    rng = np.random.default_rng(803)
    bits = rng.integers(0,2,5000,dtype=np.uint8)
    g = ('111','101')
    encoded = convolutional_encode(bits,g)
    received = 2*encoded.astype(float)-1+rng.normal(0,.95,len(encoded))
    hard = convolutional_decode((received>0).astype(np.uint8),g,15)
    soft = convolutional_decode_llr(2*received/.95**2,g,15)
    assert np.count_nonzero(soft!=bits[:len(soft)]) < np.count_nonzero(hard!=bits[:len(hard)])


def test_secded_minimum_distance_corrects_all_single_and_detects_all_double_errors():
    words = np.array(list(itertools.product([0,1],repeat=4)),dtype=np.uint8)
    codes = secded_encode(words.ravel()).reshape(-1,8)
    distances = np.count_nonzero(codes[:,None,:]!=codes[None,:,:],axis=2)
    assert distances[distances>0].min()==4
    for position in range(8):
        damaged = codes.copy()
        damaged[:,position] ^= 1
        decoded,detected = secded_decode(damaged.ravel())
        assert np.array_equal(decoded,words.ravel())
        assert not detected.any()
    for a,b in itertools.combinations(range(8),2):
        damaged = codes.copy()
        damaged[:,[a,b]] ^= 1
        assert secded_decode(damaged.ravel())[1].all()


@pytest.mark.parametrize('length',[1,7,32,101])
@pytest.mark.parametrize('rows',[1,4,16])
def test_interleaving_is_a_bijection_without_padding(length,rows):
    perm = interleaver_permutation(length,rows)
    assert np.array_equal(np.sort(perm),np.arange(length))
    x = np.arange(length)
    restored = np.empty_like(x)
    restored[perm] = x[perm]
    assert np.array_equal(restored,x)


@pytest.mark.parametrize('compression',['none','huffman','arithmetic','lz77'])
@pytest.mark.parametrize('modulation',['BPSK','QPSK','16-QAM'])
def test_soft_chain_with_scrambling_interleaving_and_arq(compression,modulation):
    cfg = LinkConfig(coding='convolutional',decoder_decision='soft',interleaver_rows=8,
                     compression=compression,modulation=modulation,noise_enabled=False,delivery_mode='reliable')
    source = text_source('Prueba blanda con LLR y CRC.')
    result = simulate(source,cfg)
    assert result.reconstructed==source.data
    assert result.metrics['exact_reconstruction']
    assert result.metrics['calibration_failed_chunks']==0
    assert result.metrics['retransmissions']==0
    assert all(c['calibration_symbols']==cfg.calibration_symbols for c in result.chunks)


def test_secded_chain_and_interleaving():
    cfg = LinkConfig(coding='secded',noise_enabled=False,interleaver_rows=16)
    source = text_source('Hamming extendido.')
    assert simulate(source,cfg).reconstructed==source.data


def test_soft_calibration_pilots_do_not_train_equalizer():
    cfg = LinkConfig(coding='convolutional',decoder_decision='soft',noise_enabled=False)
    a,b = FIRChannel(cfg),FIRChannel(cfg)
    original = b.transmit
    def modify_calibration(symbols):
        y = original(symbols)
        guard = max(16,cfg.equalizer_length+cfg.channel_memory+cfg.delay)
        start = guard+cfg.pilot_symbols-cfg.calibration_symbols-cfg.equalizer_length+1
        y[start:guard+cfg.pilot_symbols] += np.linspace(.1,.8,guard+cfg.pilot_symbols-start)*(1+.3j)
        return y
    b.transmit = modify_calibration
    first = receive_chunk(a,np.ones(20),cfg,np.random.default_rng(804))
    second = receive_chunk(b,np.ones(20),cfg,np.random.default_rng(804))
    assert np.array_equal(first['weights'],second['weights'])
    assert first['effective_noise_power']!=second['effective_noise_power']


@pytest.mark.parametrize('name,count,last',[('EPA',7,410),('EVA',9,2510)])
def test_profile_table_and_quantization(name,count,last):
    paths = profile_paths(name,250)
    assert len(paths)==count and paths[-1]['delay_ns']==last
    assert sum(p['mean_power'] for p in paths)==pytest.approx(1)
    assert max(abs(p['quantization_error_ns']) for p in paths)<=125


@pytest.mark.parametrize('scenario',['profile_epa','profile_eva','profile_eva_mobile','hidden_profile'])
def test_profile_channel_partition_invariance_and_visibility(scenario):
    cfg = LinkConfig(channel=scenario,noise_enabled=False)
    whole,split = FIRChannel(cfg),FIRChannel(cfg)
    x = np.random.default_rng(805).normal(size=300).astype(complex)
    expected = whole.transmit(x)
    actual = np.r_[split.transmit(x[:45]),split.transmit(x[45:])]
    assert np.allclose(actual,expected)
    meta = whole.public_metadata()
    if scenario=='hidden_profile':
        assert 'paths' not in meta and 'profile' not in meta
    elif scenario!='profile_eva_mobile':
        assert np.allclose(expected,np.convolve(x,whole.h)[:len(x)])


def test_soft_invalid_budget_and_coding_rejected():
    for config in [LinkConfig(decoder_decision='soft'),
                   LinkConfig(coding='convolutional',decoder_decision='soft',pilot_symbols=32)]:
        with pytest.raises(ValueError):
            config.validate()


def test_regularized_channel_estimate_known_solution_and_unpenalized_offset():
    x = np.tile([-1.,1.],4)
    X = np.column_stack([x,np.ones(8)])
    y = (.8+.3j)*x+.2-.1j
    ls,_ = fit_channel(X,y)
    ridge,_ = fit_channel(X,y,'ridge',4.)
    assert ls[0]==pytest.approx(.8+.3j)
    assert ridge[0]==pytest.approx((.8+.3j)*8/12)
    assert ridge[1]==pytest.approx(.2-.1j)


@pytest.mark.parametrize('method',['ls','ridge'])
def test_estimated_mmse_supports_hidden_channel_without_oracle(method):
    cfg = LinkConfig(channel='hidden_fixed',equalizer='estimated_mmse',channel_estimator=method,
                     equalizer_length=15,delay=5,pilot_symbols=256,noise_enabled=False)
    source = text_source('Receptor de canal estimado.')
    result = simulate(source,cfg)
    assert result.metrics['exact_reconstruction']
    assert result.channel_metadata['visibility']=='hidden'
