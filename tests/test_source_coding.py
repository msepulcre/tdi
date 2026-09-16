"""Pruebas iniciales que deben ampliarse durante la parte 1.1."""

import pytest

from tdi.source_coding import (
    arithmetic_decode,
    arithmetic_encode,
    huffman_build,
    huffman_decode,
    huffman_encode,
)


@pytest.mark.parametrize(
    "probabilities,sequence",
    [
        ([0.5, 0.5], [0, 1, 1, 0, 1]),
        ([0.6, 0.3, 0.1], [0, 2, 1, 0, 0, 1]),
    ],
)
def test_huffman_round_trip(probabilities: list[float], sequence: list[int]) -> None:
    codebook = huffman_build(probabilities)
    bits = huffman_encode(sequence, codebook)
    assert huffman_decode(bits, codebook) == sequence


@pytest.mark.parametrize(
    "probabilities,sequence",
    [
        ([0.5, 0.5], [0, 1, 1, 0, 1]),
        ([0.6, 0.3, 0.1], [0, 2, 1, 0, 0, 1]),
    ],
)
def test_arithmetic_round_trip(
    probabilities: list[float], sequence: list[int]
) -> None:
    bits = arithmetic_encode(sequence, probabilities)
    assert arithmetic_decode(bits, probabilities, len(sequence)) == sequence
