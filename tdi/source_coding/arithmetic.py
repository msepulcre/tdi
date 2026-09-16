"""Plantilla de codificacion aritmetica."""


def arithmetic_encode(
    sequence: list[int], probabilities: list[float]
) -> str:
    """Devuelve una palabra binaria que identifica el intervalo final."""
    raise NotImplementedError


def arithmetic_decode(
    bits: str, probabilities: list[float], n_symbols: int
) -> list[int]:
    """Recupera exactamente n_symbols simbolos."""
    raise NotImplementedError
