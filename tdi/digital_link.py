"""Bloques binarios para BPSK, canal AWGN real y medida de BER."""

import numpy as np


def _binary_vector(values: np.ndarray, name: str) -> np.ndarray:
    """Comprueba que una entrada sea un vector no vacío de bits enteros."""
    array = np.asarray(values)
    if array.ndim != 1 or array.size == 0:
        raise ValueError(f"{name} debe ser un vector unidimensional no vacío")
    if not (np.issubdtype(array.dtype, np.integer) or array.dtype == np.bool_):
        raise ValueError(f"{name} debe contener enteros 0 o 1")
    if np.any((array != 0) & (array != 1)):
        raise ValueError(f"{name} debe contener solo 0 y 1")
    return array.astype(np.uint8, copy=False)


def bpsk_modulate(bits: np.ndarray) -> np.ndarray:
    """Aplica 0 -> -1 y 1 -> +1, con energía unitaria por símbolo."""
    binary = _binary_vector(bits, "bits")
    return 2.0 * binary.astype(float) - 1.0


def bpsk_hard_demodulate(samples: np.ndarray) -> np.ndarray:
    """Decide 0 para muestras negativas y 1 para muestras >= 0."""
    received = np.asarray(samples)
    if received.ndim != 1 or received.size == 0:
        raise ValueError("samples debe ser un vector no vacío")
    if not np.issubdtype(received.dtype, np.number) or np.iscomplexobj(received):
        raise ValueError("samples debe contener números reales")
    if not np.all(np.isfinite(received)):
        raise ValueError("samples debe contener valores finitos")
    return (received >= 0).astype(np.uint8)


def add_awgn(
    samples: np.ndarray,
    ebn0_db: float,
    code_rate: float = 1.0,
    seed: int | None = None,
) -> np.ndarray:
    """Suma ruido N(0, 1/(2 R 10**(Eb/N0[dB]/10))) a símbolos BPSK."""
    transmitted = np.asarray(samples)
    if transmitted.ndim != 1 or transmitted.size == 0:
        raise ValueError("samples debe ser un vector no vacío")
    if not np.issubdtype(transmitted.dtype, np.number) or np.iscomplexobj(transmitted):
        raise ValueError("samples debe contener números reales")
    if not np.all(np.isfinite(transmitted)):
        raise ValueError("samples debe contener valores finitos")
    if not np.isfinite(ebn0_db):
        raise ValueError("ebn0_db debe ser finito")
    if not np.isfinite(code_rate) or not 0 < code_rate <= 1:
        raise ValueError("code_rate debe pertenecer a (0,1]")
    sigma = np.sqrt(1.0 / (2.0 * code_rate * 10.0 ** (ebn0_db / 10.0)))
    rng = np.random.default_rng(seed)
    return transmitted.astype(float) + rng.normal(0.0, sigma, transmitted.shape)


def bit_error_rate(reference: np.ndarray, estimate: np.ndarray) -> float:
    """Devuelve la fracción de posiciones diferentes en dos tramas alineadas."""
    original = _binary_vector(reference, "reference")
    decoded = _binary_vector(estimate, "estimate")
    if original.size != decoded.size:
        raise ValueError("reference y estimate deben tener la misma longitud")
    return float(np.count_nonzero(original != decoded) / original.size)
