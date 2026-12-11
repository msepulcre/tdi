"""Pruebas explicadas de las funciones de codificación de fuente de 1.1."""

# pytest aporta parametrización, comparación aproximada y errores esperados.
import pytest

# Importamos las magnitudes de teoría que calcularemos en las pruebas.
from tdi.metrics import average_code_length, bit_rate, efficiency, entropy, redundancy
# Importamos ambos codificadores y decodificadores implementados por separado.
from tdi.source_coding import (
    arithmetic_decode,
    arithmetic_encode,
    huffman_build,
    huffman_decode,
    huffman_encode,
)
# Las fuentes generan secuencias reproducibles y verifican distribuciones.
from tdi.sources import extension_probabilities, generate_sequence, validate_probabilities


# Probamos un modelo uniforme y otro no uniforme sin duplicar el test.
@pytest.mark.parametrize(
    "probabilities,sequence",
    [
        ([0.5, 0.5], [0, 1, 1, 0, 1]),
        ([0.6, 0.3, 0.1], [0, 2, 1, 0, 0, 1]),
    ],
)
def test_huffman_round_trip(probabilities: list[float], sequence: list[int]) -> None:
    # Construimos el mismo diccionario que conocerá el receptor.
    codebook = huffman_build(probabilities)
    # Convertimos los símbolos a la palabra binaria correspondiente.
    bits = huffman_encode(sequence, codebook)
    # Una decodificación correcta debe reconstruir todos los símbolos y su orden.
    assert huffman_decode(bits, codebook) == sequence


# La codificación aritmética usa los mismos dos modelos de referencia.
@pytest.mark.parametrize(
    "probabilities,sequence",
    [
        ([0.5, 0.5], [0, 1, 1, 0, 1]),
        ([0.6, 0.3, 0.1], [0, 2, 1, 0, 0, 1]),
    ],
)
def test_arithmetic_round_trip(probabilities: list[float], sequence: list[int]) -> None:
    # El codificador representa toda la secuencia con una palabra de bits.
    bits = arithmetic_encode(sequence, probabilities)
    # El receptor necesita el modelo y el número de símbolos originales.
    assert arithmetic_decode(bits, probabilities, len(sequence)) == sequence


def test_huffman_code_is_prefix_free() -> None:
    # Una fuente con cuatro probabilidades induce palabras de varios tamaños.
    codebook = huffman_build([0.4, 0.3, 0.2, 0.1])
    # Extraemos las palabras para comparar todas las parejas posibles.
    words = list(codebook.values())
    # Ninguna palabra distinta puede ser prefijo de otra.
    assert all(a == b or not b.startswith(a) for a in words for b in words)


def test_huffman_incomplete_word_is_rejected() -> None:
    # Elegimos un código con al menos una palabra de más de un bit.
    codebook = huffman_build([0.6, 0.25, 0.15])
    # Cortar el último bit de la palabra más larga deja una trama incompleta.
    long_word = max(codebook.values(), key=len)
    # El decodificador debe rechazar esa trama, no emitir un símbolo erróneo.
    with pytest.raises(ValueError):
        huffman_decode(long_word[:-1], codebook)


# Estos cuatro modelos incumplen respectivamente longitud, suma, signo y finitud.
@pytest.mark.parametrize(
    "probabilities",
    [[], [0.4, 0.4], [-0.1, 1.1], [float("nan"), 1.0]],
)
def test_invalid_probabilities_are_rejected(probabilities: list[float]) -> None:
    # Una fuente inválida debe causar un error explícito.
    with pytest.raises(ValueError):
        validate_probabilities(probabilities)


def test_generation_is_reproducible() -> None:
    # La primera llamada fija el modelo, N y la semilla.
    first = generate_sequence([0.6, 0.3, 0.1], 100, seed=17)
    # Una segunda llamada con los mismos argumentos debe coincidir exactamente.
    second = generate_sequence([0.6, 0.3, 0.1], 100, seed=17)
    assert first == second


def test_metrics_known_case() -> None:
    # Las longitudes 1,2,2 y las probabilidades 1/2,1/4,1/4 dan H=L=1,5.
    probabilities = [0.5, 0.25, 0.25]
    codebook = {0: "0", 1: "10", 2: "11"}
    # approx evita exigir igualdad bit a bit en cálculos de punto flotante.
    assert entropy(probabilities) == pytest.approx(1.5)
    assert average_code_length(probabilities, codebook) == pytest.approx(1.5)
    # Cinco bits entre tres símbolos dan una tasa de 5/3.
    assert bit_rate("01011", 3) == pytest.approx(5 / 3)
    # Restar H produce 1/6 de redundancia por símbolo.
    assert redundancy(1.5, 5 / 3) == pytest.approx(1 / 6)
    # Dividir H por 5/3 produce eficiencia 0,9.
    assert efficiency(1.5, 5 / 3) == pytest.approx(0.9)


def test_arithmetic_long_sequence_uses_exact_intervals() -> None:
    # Dos mil símbolos hacen muy pequeño el intervalo final.
    probabilities = [0.6, 0.3, 0.1]
    # La semilla fija permite reproducir exactamente la prueba.
    sequence = generate_sequence(probabilities, 2000, seed=83)
    # El algoritmo racional no pierde precisión aunque el bloque sea largo.
    bits = arithmetic_encode(sequence, probabilities)
    assert arithmetic_decode(bits, probabilities, len(sequence)) == sequence


def test_second_extension_has_correct_probabilities() -> None:
    # Cada bloque de dos símbolos tiene probabilidad producto por falta de memoria.
    blocks = extension_probabilities([0.7, 0.3], 2)
    # Verificamos también el orden que se utiliza para indexar S10.
    assert list(blocks) == [(0, 0), (0, 1), (1, 0), (1, 1)]
    assert list(blocks.values()) == pytest.approx([0.49, 0.21, 0.21, 0.09])


def test_uniform_power_of_two_sources_reach_entropy() -> None:
    # Para 2 y 16 símbolos equiprobables existe un código fijo óptimo.
    for alphabet_size in (2, 16):
        # La probabilidad de cada símbolo es el inverso del tamaño del alfabeto.
        probabilities = [1 / alphabet_size] * alphabet_size
        # La longitud media de Huffman debe coincidir con la entropía.
        length = average_code_length(probabilities, huffman_build(probabilities))
        assert length == pytest.approx(entropy(probabilities))
