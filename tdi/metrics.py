"""Métricas comunes de codificación de fuente, en bits por símbolo."""

# El logaritmo en base dos expresa información en bits.
from math import log2

# La misma validación evita cálculos con distribuciones imposibles.
from .sources import validate_probabilities


def entropy(probabilities: list[float]) -> float:
    """Calcula H(X)=-sum_x p(x) log2 p(x), en bits por símbolo."""
    # Verificamos que las probabilidades sean finitas, no negativas y sumen uno.
    validate_probabilities(probabilities)
    # Definimos 0 log(0)=0: por ello excluimos los términos con p=0.
    return -sum(p * log2(p) for p in probabilities if p > 0)


def average_code_length(
    probabilities: list[float], codebook: dict[int, str]
) -> float:
    """Calcula E[l(X)] para un diccionario de palabras binarias."""
    # La media solo tiene sentido para una distribución válida.
    validate_probabilities(probabilities)
    # Cada índice de la lista representa exactamente un símbolo del alfabeto.
    expected_symbols = set(range(len(probabilities)))
    # El código debe definir una palabra para cada símbolo, sin símbolos extra.
    if set(codebook) != expected_symbols:
        raise ValueError("El diccionario debe contener todos los simbolos")
    # Una palabra vacía o no binaria no sirve para este cálculo.
    if any(not word or set(word) - {"0", "1"} for word in codebook.values()):
        raise ValueError("Las palabras deben ser cadenas binarias no vacias")
    # Ponderamos la longitud de cada palabra por la probabilidad de su símbolo.
    return sum(p * len(codebook[symbol]) for symbol, p in enumerate(probabilities))


def bit_rate(encoded_bits: str, n_symbols: int) -> float:
    """Divide los bits codificados por el número de símbolos de entrada."""
    # Una secuencia vacía no permite definir bits por símbolo.
    if n_symbols <= 0:
        raise ValueError("n_symbols debe ser positivo")
    # len mide la longitud de la cadena binaria de salida.
    return len(encoded_bits) / n_symbols


def redundancy(source_entropy: float, rate: float) -> float:
    """Calcula la redundancia R-H(X), en bits por símbolo."""
    # Restamos el límite entrópico a la tasa obtenida.
    return rate - source_entropy


def efficiency(source_entropy: float, rate: float) -> float:
    """Calcula la eficiencia eta=H(X)/R."""
    # Evitamos divisiones por cero y tasas negativas sin sentido físico.
    if rate <= 0:
        raise ValueError("La tasa debe ser positiva")
    # La eficiencia compara la entropía con la longitud o tasa medida.
    return source_entropy / rate
