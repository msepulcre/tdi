"""Plantilla de codificacion de Huffman."""


def huffman_build(probabilities: list[float]) -> dict[int, str]:
    """Construye el diccionario simbolo -> palabra binaria."""
    raise NotImplementedError


def huffman_encode(sequence: list[int], codebook: dict[int, str]) -> str:
    """Codifica una secuencia y devuelve una cadena de bits."""
    raise NotImplementedError


def huffman_decode(bits: str, codebook: dict[int, str]) -> list[int]:
    """Decodifica los bits y detecta entradas invalidas o incompletas."""
    raise NotImplementedError
