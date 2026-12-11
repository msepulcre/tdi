"""Adaptadores de FECConv para codificación convolucional de tasa 1/2.

La implementación manual anterior se conserva, íntegramente comentada, en
convolutional_manual_comentado.py para consulta docente; no se ejecuta.
"""

import numpy as np
from sk_dsp_comm.fec_conv import FECConv

from tdi.digital_link import _binary_vector


def _check_generators(generators: tuple[str, str]) -> int:
    """Valida el par (G1, G2) y devuelve su longitud de restricción L."""
    if not isinstance(generators, tuple) or len(generators) != 2:
        raise ValueError("generators debe ser una tupla (G1, G2)")
    if not all(isinstance(generator, str) for generator in generators):
        raise ValueError("Cada generador debe ser una cadena binaria")
    g1, g2 = generators
    if len(g1) != len(g2) or len(g1) < 2:
        raise ValueError("Los generadores deben tener igual longitud L >= 2")
    if any(set(generator) - {"0", "1"} for generator in generators):
        raise ValueError("Los generadores solo pueden contener 0 y 1")
    if g1[0] != "1" or g2[0] != "1":
        raise ValueError("Ambos generadores deben incluir el bit actual")
    return len(g1)


def convolutional_encode(bits: np.ndarray, generators: tuple[str, str]) -> np.ndarray:
    """Codifica N bits desde estado cero y devuelve 2N bits G1,G2,..."""
    length = _check_generators(generators)
    information = _binary_vector(bits, "bits")
    encoder = FECConv(generators, Depth=5 * length)
    initial_state = "0" * (length - 1)
    encoded, _final_state = encoder.conv_encoder(information.astype(int), initial_state)
    return np.asarray(encoded, dtype=np.uint8)


def convolutional_decode(
    values: np.ndarray,
    generators: tuple[str, str],
    decision_depth: int,
) -> np.ndarray:
    """Decodifica decisiones duras con FECConv y devuelve N-D+1 bits."""
    _check_generators(generators)
    received = _binary_vector(values, "values")
    if received.size % 2:
        raise ValueError("La entrada de tasa 1/2 debe tener longitud par")
    n_information = received.size // 2
    if (
        not isinstance(decision_depth, int)
        or isinstance(decision_depth, bool)
        or not 1 <= decision_depth <= n_information
    ):
        raise ValueError("decision_depth debe ser entero y estar entre 1 y N")
    decoder = FECConv(generators, Depth=decision_depth)
    decoded = decoder.viterbi_decoder(received.astype(int), metric_type="hard")
    return np.asarray(decoded, dtype=np.uint8)


def convolutional_decode_soft(
    values: np.ndarray,
    generators: tuple[str, str],
    decision_depth: int,
    quant_level: int,
) -> np.ndarray:
    """Adapta las muestras cuantificadas al Viterbi blando de FECConv."""
    _check_generators(generators)
    if not isinstance(quant_level, int) or isinstance(quant_level, bool) or not 1 <= quant_level <= 8:
        raise ValueError("quant_level debe ser un entero entre 1 y 8")
    received = np.asarray(values, dtype=float)
    maximum = 2**quant_level - 1
    if received.ndim != 1 or received.size % 2 or not np.all(np.isfinite(received)):
        raise ValueError("values debe ser un vector real finito de longitud par")
    if np.any((received < 0) | (received > maximum)):
        raise ValueError("Los niveles blandos quedan fuera del rango de cuantificación")
    n_information = received.size // 2
    if (
        not isinstance(decision_depth, int)
        or isinstance(decision_depth, bool)
        or not 1 <= decision_depth <= n_information
    ):
        raise ValueError("decision_depth debe ser entero y estar entre 1 y N")
    decoder = FECConv(generators, Depth=decision_depth)
    decoded = decoder.viterbi_decoder(received, metric_type="soft", quant_level=quant_level)
    return np.asarray(decoded, dtype=np.uint8)
