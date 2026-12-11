"""Comprobaciones docentes de la cadena digital y los códigos de canal 2.1."""

import numpy as np
import pytest

from tdi.channel_coding import (
    convolutional_decode,
    convolutional_encode,
    hamming_decode,
    hamming_encode,
    hamming_parameters,
)
from tdi.digital_link import (
    add_awgn,
    bit_error_rate,
    bpsk_hard_demodulate,
    bpsk_modulate,
)


def test_bpsk_round_trip_without_noise() -> None:
    bits = np.array([0, 1, 1, 0, 0, 1], dtype=int)
    symbols = bpsk_modulate(bits)
    assert np.array_equal(symbols, [-1, 1, 1, -1, -1, 1])
    assert np.array_equal(bpsk_hard_demodulate(symbols), bits)


def test_awgn_is_reproducible() -> None:
    symbols = np.ones(32)
    first = add_awgn(symbols, ebn0_db=3.0, code_rate=0.5, seed=1234)
    second = add_awgn(symbols, ebn0_db=3.0, code_rate=0.5, seed=1234)
    assert np.array_equal(first, second)


@pytest.mark.parametrize("j,expected", [(3, (7, 4, 4 / 7)), (6, (63, 57, 57 / 63))])
def test_hamming_parameters(j: int, expected: tuple[int, int, float]) -> None:
    n, k, rate = hamming_parameters(j)
    assert (n, k) == expected[:2]
    assert rate == pytest.approx(expected[2])


def test_hamming_corrects_one_error() -> None:
    information = np.array([1, 0, 1, 1], dtype=int)
    encoded = hamming_encode(information, parity_bits=3)
    received = encoded.copy()
    received[2] ^= 1
    assert np.array_equal(hamming_decode(received, parity_bits=3), information)


def test_hamming_corrects_one_error_in_each_of_two_blocks() -> None:
    information = np.array([1, 0, 1, 1, 0, 1, 0, 0], dtype=int)
    encoded = hamming_encode(information, parity_bits=3)
    received = encoded.copy()
    received[[2, 10]] ^= 1
    assert np.array_equal(hamming_decode(received, parity_bits=3), information)


def test_convolutional_encoder_known_sequence() -> None:
    encoded = convolutional_encode(np.array([1, 0, 1]), generators=("111", "101"))
    assert np.array_equal(encoded, np.array([1, 1, 1, 0, 0, 0]))


@pytest.mark.parametrize("generators,depth", [(('111', '101'), 15), (('1011011', '1111001'), 35)])
def test_viterbi_noiseless_alignment(generators: tuple[str, str], depth: int) -> None:
    information = np.random.default_rng(2026).integers(0, 2, 128)
    encoded = convolutional_encode(information, generators)
    decoded = convolutional_decode(encoded, generators, depth)
    assert decoded.size == information.size - depth + 1
    assert np.array_equal(decoded, information[: decoded.size])


@pytest.mark.parametrize("bits", [np.array([0, 2]), np.array([-1, 1])])
def test_invalid_bits_are_rejected(bits: np.ndarray) -> None:
    with pytest.raises(ValueError):
        bpsk_modulate(bits)
    with pytest.raises(ValueError):
        convolutional_encode(bits, ("111", "101"))


@pytest.mark.parametrize("rate", [0.0, -0.5, 1.2, np.nan])
def test_invalid_code_rate_is_rejected(rate: float) -> None:
    with pytest.raises(ValueError):
        add_awgn(np.ones(8), ebn0_db=2.0, code_rate=rate, seed=1)


def test_incompatible_block_lengths_are_rejected() -> None:
    with pytest.raises(ValueError):
        hamming_encode(np.zeros(5, dtype=int), parity_bits=3)
    with pytest.raises(ValueError):
        hamming_decode(np.zeros(8, dtype=int), parity_bits=3)
    with pytest.raises(ValueError):
        convolutional_decode(np.zeros(5, dtype=int), ("111", "101"), 2)


def test_ber_rejects_unaligned_vectors() -> None:
    with pytest.raises(ValueError):
        bit_error_rate(np.array([0, 1]), np.array([0]))


def test_awgn_variance_includes_code_rate() -> None:
    reference = np.ones(100_000)
    noise = add_awgn(reference, ebn0_db=0.0, code_rate=0.5, seed=7) - reference
    assert float(np.var(noise)) == pytest.approx(1.0, rel=0.02)
