"""Metricas comunes de codificacion de fuente."""


def entropy(probabilities: list[float]) -> float:
    """Calcula H(X) en bits por simbolo."""
    raise NotImplementedError


def average_code_length(
    probabilities: list[float], codebook: dict[int, str]
) -> float:
    """Calcula la longitud media teorica de un codigo."""
    raise NotImplementedError


def bit_rate(encoded_bits: str, n_symbols: int) -> float:
    """Calcula la tasa obtenida en bits por simbolo."""
    raise NotImplementedError


def redundancy(source_entropy: float, rate: float) -> float:
    """Calcula la redundancia R - H(X)."""
    raise NotImplementedError


def efficiency(source_entropy: float, rate: float) -> float:
    """Calcula eta = H(X) / R."""
    raise NotImplementedError
