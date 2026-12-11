"""Validación, generación y extensión de fuentes discretas sin memoria."""

# product enumera todas las tuplas posibles de símbolos de un bloque.
from itertools import product

# NumPy aporta vectores, comprobaciones numéricas y el generador aleatorio.
import numpy as np


def validate_probabilities(probabilities: list[float]) -> None:
    """Verifica que el vector representa una distribución de probabilidad."""
    # Una fuente necesita al menos un símbolo en su alfabeto.
    if len(probabilities) == 0:
        raise ValueError("La distribucion no puede estar vacia")
    # Convertimos la entrada a números reales para usar las funciones de NumPy.
    values = np.asarray(probabilities, dtype=float)
    # Rechazamos matrices, infinitos y valores que no sean números.
    if values.ndim != 1 or not np.all(np.isfinite(values)):
        raise ValueError("Las probabilidades deben ser numeros finitos")
    # Ninguna probabilidad puede ser negativa.
    if np.any(values < 0):
        raise ValueError("Las probabilidades no pueden ser negativas")
    # Admitimos un pequeño error de redondeo, pero la suma debe valer uno.
    if not np.isclose(values.sum(), 1.0, rtol=0.0, atol=1e-12):
        raise ValueError("Las probabilidades deben sumar uno")


def generate_sequence(
    probabilities: list[float], n_symbols: int, seed: int
) -> list[int]:
    """Genera símbolos enteros reproducibles con la distribución indicada."""
    # Comprobamos el modelo antes de pedir muestras al generador aleatorio.
    validate_probabilities(probabilities)
    # bool es una subclase de int, pero no debe aceptarse como longitud.
    if not isinstance(n_symbols, int) or isinstance(n_symbols, bool):
        raise TypeError("n_symbols debe ser un entero")
    # La secuencia puede estar vacía, pero nunca tener longitud negativa.
    if n_symbols < 0:
        raise ValueError("n_symbols no puede ser negativo")
    # La misma semilla reconstruye el mismo estado inicial del generador.
    rng = np.random.default_rng(seed)
    # Los símbolos son los índices 0, 1, ..., K-1 del vector de probabilidades.
    return rng.choice(len(probabilities), size=n_symbols, p=probabilities).tolist()


def extension_probabilities(
    probabilities: list[float], order: int
) -> dict[tuple[int, ...], float]:
    """Calcula la probabilidad de cada bloque de una extensión de fuente."""
    # La extensión utiliza la distribución original de un solo símbolo.
    validate_probabilities(probabilities)
    # El orden indica cuántos símbolos originales contiene cada bloque.
    if not isinstance(order, int) or isinstance(order, bool) or order <= 0:
        raise ValueError("El orden debe ser un entero positivo")
    # Construimos el alfabeto original con índices enteros.
    symbols = range(len(probabilities))
    # En una fuente sin memoria, P(x_1,...,x_n) es el producto de las P(x_i).
    return {
        block: float(np.prod([probabilities[symbol] for symbol in block]))
        for block in product(symbols, repeat=order)
    }
