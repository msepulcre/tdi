"""Fuentes discretas sin memoria y utilidades relacionadas."""

from itertools import product

import numpy as np


def validate_probabilities(probabilities: list[float]) -> None:
    """Comprueba que las probabilidades definen una distribucion valida."""
    raise NotImplementedError


def generate_sequence(
    probabilities: list[float], n_symbols: int, seed: int
) -> list[int]:
    """Genera una secuencia reproducible con la distribucion indicada."""
    raise NotImplementedError


def extension_probabilities(
    probabilities: list[float], order: int
) -> dict[tuple[int, ...], float]:
    """Devuelve las probabilidades producto de una extension de fuente."""
    validate_probabilities(probabilities)
    if not isinstance(order, int) or isinstance(order, bool) or order <= 0:
        raise ValueError("order debe ser un entero positivo")

    symbols = range(len(probabilities))
    return {
        block: float(np.prod([probabilities[symbol] for symbol in block]))
        for block in product(symbols, repeat=order)
    }
