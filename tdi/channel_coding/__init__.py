"""Códigos de canal reutilizables del sistema digital."""

from .block import hamming_decode, hamming_encode, hamming_parameters
from .secded import secded_encode, secded_decode
from .convolutional import (convolutional_decode, convolutional_encode,
                            convolutional_decode_soft, convolutional_decode_unquantized)

__all__ = [
    "convolutional_decode",
    "convolutional_encode",
    "convolutional_decode_soft",
    "convolutional_decode_unquantized",
    "hamming_decode",
    "hamming_encode",
    "hamming_parameters",
    "secded_encode",
    "secded_decode",
]
