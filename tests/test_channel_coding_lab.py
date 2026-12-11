"""Comprobaciones docentes de integración para la Parte 2.2."""

import numpy as np
from sk_dsp_comm.fec_conv import FECConv

from tdi.channel_coding.convolutional import convolutional_decode_soft, convolutional_encode


GENERATORS = ("1011011", "1111001")
PATTERNS = (("1110", "1101"), ("101", "110"), ("11100", "10110"))


def test_soft_decoder_noiseless():
    information = np.random.default_rng(42).integers(0, 2, 120, dtype=np.uint8)
    encoded = convolutional_encode(information, GENERATORS)
    for quant_level in (3, 6):
        received = encoded * (2**quant_level - 1)
        decoded = convolutional_decode_soft(received, GENERATORS, 35, quant_level)
        assert np.array_equal(decoded, information[:86])


def test_puncture_rates_and_erasures_noiseless():
    information = np.random.default_rng(43).integers(0, 2, 120, dtype=np.uint8)
    encoded = convolutional_encode(information, GENERATORS)
    for pattern, expected_rate in zip(PATTERNS, (2 / 3, 3 / 4, 5 / 6)):
        code = FECConv(GENERATORS, Depth=35)
        punctured = code.puncture(encoded, pattern)
        assert len(information) / len(punctured) == expected_rate
        unquantized = code.depuncture(punctured, pattern, erase_value=0.5)
        decoded = code.viterbi_decoder(unquantized, metric_type="unquant")
        assert np.array_equal(decoded, information[:86])
