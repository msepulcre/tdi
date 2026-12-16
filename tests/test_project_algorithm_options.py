from dataclasses import replace

import numpy as np
import pytest

from tdi.channel_coding import reed_solomon
from tdi.final_project.config import LinkConfig
from tdi.final_project.receiver import fit_channel, track_channel
from tdi.final_project.simulation import simulate
from tdi.final_project.sources import Source


def test_reed_solomon_short_last_word_and_byte_errors():
    original = bytes(range(251))
    encoded = bytearray(reed_solomon.encode(original, 8))
    assert len(encoded) == len(original) + 2 * 8
    for position in (1, 23, 102, 254, 255, 258, 261, 266):
        encoded[position] ^= 0xA7
    assert reed_solomon.decode(encoded, 8) == (original, False)


def test_rs_failure_keeps_frame_length_and_prevents_ack(monkeypatch):
    from tdi.final_project import simulation

    receive_attempt = simulation._receive_attempt

    def damage_parity(*args, **kwargs):
        observed, *diagnostics = receive_attempt(*args, **kwargs)
        # A systematic frame remains CRC-valid if only its RS parity is damaged.
        observed[-8 * 8:] ^= 1
        return (observed, *diagnostics)

    monkeypatch.setattr(simulation, '_receive_attempt', damage_parity)
    cfg = LinkConfig(coding='reed_solomon', rs_parity_bytes=8, noise_enabled=False,
                     channel='known_flat', delivery_mode='reliable', max_retransmissions=1)
    result = simulate(Source(b'A short packet'), cfg)
    assert result.metrics['crc_failed_attempts'] == 0
    assert result.metrics['nack_messages'] == 2
    assert result.metrics['fec_detected_uncorrectable_attempts'] == 2


def test_kalman_at_zero_process_variance_matches_joint_complex_ls():
    rng = np.random.default_rng(42)
    design = np.column_stack((rng.normal(size=(30, 2)) + 1j*rng.normal(size=(30, 2)), np.ones(30)))
    observations = design @ [.8 + .2j, .1 - .3j, .13j] + rng.normal(size=30)*.02
    _, _, state = track_channel(design[:10], observations[:10], np.arange(10), 0., None)
    tracked, _, _ = track_channel(design[10:], observations[10:], np.arange(100, 120), 0., state)
    expected, _ = fit_channel(design, observations)
    np.testing.assert_allclose(tracked, expected, atol=1e-12)


@pytest.mark.parametrize('equalizer,tracking', [('zf', False), ('nlms', True), ('lms', True)])
@pytest.mark.parametrize('modulation', ['BPSK','QPSK','16-QAM'])
def test_new_options_round_trip_without_noise(equalizer, tracking, modulation):
    cfg = LinkConfig(coding='reed_solomon', compression='huffman', modulation=modulation,
                     equalizer=equalizer, decision_directed=tracking, channel_estimator='kalman',
                     channel='known_flat', taps=((1.,0.),), channel_memory=1, equalizer_length=1,
                     noise_enabled=False, step=.08, pilot_symbols=128, pilot_interval=64,
                     source_block_bytes=32, delivery_mode='reliable')
    source = Source(b'Canal complejo y seguimiento. ' * 3)
    result = simulate(source, cfg)
    assert result.reconstructed == source.data
    assert result.metrics['nack_messages'] == 0


@pytest.mark.parametrize('modulation', ['BPSK','QPSK','16-QAM'])
def test_dfe_cancels_complex_echoes_using_previous_decisions(modulation):
    cfg = LinkConfig(coding='none', modulation=modulation, equalizer='dfe',
                     taps=((.9,.35),(.65,-.3),(-.4,.15)), offset=(.2,-.25),
                     equalizer_length=1, dfe_feedback_length=2, noise_enabled=False,
                     pilot_symbols=64, pilot_interval=37, source_block_bytes=32)
    source = Source(bytes(range(123)))
    result = simulate(source,cfg)
    assert result.reconstructed==source.data
    assert result.metrics['ber_before_fec']==0.
    assert len(result.chunks)>1


def test_dfe_rejects_insufficient_training():
    cfg = LinkConfig(equalizer='dfe',equalizer_length=7,dfe_feedback_length=5,pilot_symbols=16)
    with pytest.raises(ValueError,match='Aumenta los pilotos'):
        cfg.validate()


def test_dfe_can_use_fewer_pilots_than_r12_requires():
    cfg = LinkConfig(coding='none',equalizer='dfe',equalizer_length=1,dfe_feedback_length=1,
                     channel_memory=16,pilot_symbols=12,noise_enabled=False)
    source = Source(b'Canal sin diagnostico')
    result = simulate(source,cfg)
    assert result.reconstructed==source.data
    assert all(row['channel_estimation_failed'] for row in result.chunks)
    assert all(row['estimated_h0_i'] is None for row in result.chunks)


def test_dfe_survives_intermittent_r12_failure(tmp_path,monkeypatch):
    import csv
    from tdi.final_project import receiver
    from tdi.final_project.reporting import save_experiment

    cfg = LinkConfig(coding='none',equalizer='dfe',noise_enabled=False,pilot_interval=64)
    source = Source(b'Comparacion con los mismos pilotos y muestras')
    expected = simulate(source,cfg)
    fit = receiver.fit_channel
    calls = 0

    def intermittent_failure(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls%2:
            raise np.linalg.LinAlgError('Fallo de R12')
        return fit(*args,**kwargs)

    monkeypatch.setattr(receiver,'fit_channel',intermittent_failure)
    result = simulate(source,cfg)
    assert result.reconstructed==expected.reconstructed==source.data
    np.testing.assert_array_equal(result.constellation,expected.constellation)
    folder = save_experiment(result,tmp_path)
    with (folder/'entrenamiento.csv').open(encoding='utf-8-sig',newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]['channel_estimation_failed']=='True' and rows[0]['estimated_h0_i']==''
    assert rows[1]['channel_estimation_failed']=='False' and rows[1]['estimated_h0_i']!=''
    calls = 0
    with pytest.raises(np.linalg.LinAlgError,match='Fallo de R12'):
        simulate(source,replace(cfg,equalizer='zf'))


def test_decision_tracking_rejects_incompatible_equalizer_and_soft_output():
    cfg = LinkConfig(equalizer='lms', decision_directed=True)
    with pytest.raises(ValueError, match='seguimiento dirigido'):
        replace(cfg, equalizer='zf').validate()
    with pytest.raises(ValueError, match='seguimiento dirigido'):
        replace(cfg, coding='convolutional', decoder_decision='soft').validate()
