"""Interfaz Hamming alrededor de scikit-dsp-comm con validación explícita."""

import numpy as np
from sk_dsp_comm.fec_block import FECHamming

from tdi.digital_link import _binary_vector


def hamming_parameters(parity_bits: int) -> tuple[int, int, float]:
    """Devuelve n=2**j-1, k=n-j y R=k/n para j bits de paridad."""
    if not isinstance(parity_bits, int) or isinstance(parity_bits, bool) or parity_bits < 2:
        raise ValueError("parity_bits debe ser un entero >= 2")
    n = 2**parity_bits - 1
    k = n - parity_bits
    return n, k, k / n


def hamming_encode(bits: np.ndarray, parity_bits: int) -> np.ndarray:
    """Codifica una concatenación de bloques completos de k bits."""
    _, k, _ = hamming_parameters(parity_bits)
    information = _binary_vector(bits, "bits")
    if information.size % k != 0:
        raise ValueError(f"La longitud de bits debe ser múltiplo de k={k}")
    encoded = FECHamming(parity_bits).hamm_encoder(information.astype(int))
    return np.asarray(encoded, dtype=np.uint8)


def hamming_decode(bits: np.ndarray, parity_bits: int) -> np.ndarray:
    """Corrige un error por palabra y recupera los bloques de información."""
    n, _, _ = hamming_parameters(parity_bits)
    received = _binary_vector(bits, "bits")
    if received.size % n != 0:
        raise ValueError(f"La longitud de bits debe ser múltiplo de n={n}")
    decoded = FECHamming(parity_bits).hamm_decoder(received.astype(int))
    return np.asarray(decoded, dtype=np.uint8)
