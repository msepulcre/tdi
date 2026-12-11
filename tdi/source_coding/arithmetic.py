"""Codificación aritmética exacta mediante intervalos racionales."""

# Fraction evita redondeos al actualizar intervalos muy estrechos.
from fractions import Fraction
# El mínimo común múltiplo permite convertir probabilidades a pesos enteros.
from math import lcm

# Comprobamos que la fuente sea una distribución válida.
from tdi.sources import validate_probabilities


def _integer_model(probabilities: list[float]) -> tuple[list[int], int]:
    # Rechazamos fuentes inválidas antes de construir el modelo entero.
    validate_probabilities(probabilities)
    # str(p) conserva los decimales escritos, por ejemplo 0.1 = 1/10.
    fractions = [Fraction(str(p)) for p in probabilities]
    # La normalización corrige pequeños errores decimales admitidos al validar.
    total_fraction = sum(fractions)
    normalized = [value / total_fraction for value in fractions]
    # Buscamos un denominador común exacto para todas las probabilidades.
    denominator = 1
    for value in normalized:
        denominator = lcm(denominator, value.denominator)
    # Cada probabilidad pasa a un número entero de unidades de ese denominador.
    weights = [value.numerator * (denominator // value.denominator) for value in normalized]
    # Devolvemos los pesos y su total para subdividir intervalos sin flotantes.
    return weights, sum(weights)


def _cumulative(weights: list[int]) -> list[int]:
    # El primer límite acumulado es cero.
    result = [0]
    # Cada suma acumulada marca el extremo superior de un símbolo.
    for weight in weights:
        result.append(result[-1] + weight)
    # La última entrada coincide con el peso total.
    return result


def arithmetic_encode(
    sequence: list[int], probabilities: list[float]
) -> str:
    """Devuelve una palabra binaria cuyo intervalo cabe en el intervalo final."""
    # Preparamos el modelo y los límites acumulados de sus símbolos.
    weights, total = _integer_model(probabilities)
    cumulative = _cumulative(weights)
    # [low/denominator, high/denominator) empieza como [0,1).
    low, high, denominator = 0, 1, 1
    # Cada símbolo reduce el intervalo en proporción a su probabilidad.
    for symbol in sequence:
        # Un índice fuera del alfabeto no tiene subintervalo asignado.
        if not isinstance(symbol, int) or not 0 <= symbol < len(weights):
            raise ValueError(f"Simbolo fuera del alfabeto: {symbol}")
        # Un símbolo imposible tampoco puede aparecer en una secuencia válida.
        if weights[symbol] == 0:
            raise ValueError(f"El simbolo {symbol} tiene probabilidad nula")
        # width es el ancho expresado con el denominador actual.
        width = high - low
        # Escalamos límites y elegimos la porción correspondiente al símbolo.
        low, high = (
            low * total + width * cumulative[symbol],
            low * total + width * cumulative[symbol + 1],
        )
        # El nuevo denominador incorpora la escala del modelo.
        denominator *= total

    # Por convenio, la secuencia vacía se representa con un único bit.
    if not sequence:
        return "0"

    # Empezamos con una palabra de un bit y buscamos la menor longitud válida.
    length = 1
    while True:
        # Una palabra de length bits divide [0,1) en 2**length celdas.
        scale = 1 << length
        # Redondeamos hacia arriba el inicio del intervalo fuente a esa rejilla.
        value = (low * scale + denominator - 1) // denominator
        # Exigimos que la celda completa quede dentro del intervalo final.
        # Esto hace decodificable la palabra al conocer el número de símbolos.
        if (value + 1) * denominator <= high * scale:
            # Añadimos ceros a la izquierda hasta alcanzar la longitud buscada.
            return format(value, f"0{length}b")
        # Si la rejilla era demasiado gruesa, probamos un bit adicional.
        length += 1


def arithmetic_decode(
    bits: str, probabilities: list[float], n_symbols: int
) -> list[int]:
    """Recupera exactamente n_symbols símbolos a partir de la palabra."""
    # La palabra debe ser no vacía y estrictamente binaria.
    if set(bits) - {"0", "1"} or not bits:
        raise ValueError("La palabra debe ser una cadena binaria no vacia")
    # bool se rechaza aunque técnicamente sea una subclase de int en Python.
    if not isinstance(n_symbols, int) or isinstance(n_symbols, bool) or n_symbols < 0:
        raise ValueError("n_symbols debe ser un entero no negativo")
    # No hay símbolos que reconstruir en una secuencia vacía.
    if n_symbols == 0:
        return []

    # Empleamos exactamente el mismo modelo que en el codificador.
    weights, total = _integer_model(probabilities)
    cumulative = _cumulative(weights)
    # El valor de la palabra representa el extremo izquierdo de su celda.
    code_value = int(bits, 2)
    code_scale = 1 << len(bits)
    # Restablecemos el intervalo de trabajo inicial y la salida vacía.
    low, high, denominator = 0, 1, 1
    decoded: list[int] = []

    # La longitud externa delimita la secuencia; no se envía en esta palabra.
    for _ in range(n_symbols):
        # Precalculamos el ancho y la escala del siguiente símbolo.
        width = high - low
        next_denominator = denominator * total
        # Buscaremos qué subintervalo contiene la palabra binaria.
        chosen = None
        # Inspeccionamos cada símbolo posible del alfabeto.
        for symbol, weight in enumerate(weights):
            # Un símbolo imposible ocupa un intervalo vacío.
            if weight == 0:
                continue
            # Calculamos sus límites con aritmética entera exacta.
            candidate_low = low * total + width * cumulative[symbol]
            candidate_high = low * total + width * cumulative[symbol + 1]
            # Comparamos fracciones por productos cruzados, sin redondeo.
            scaled_code = code_value * next_denominator
            if candidate_low * code_scale <= scaled_code < candidate_high * code_scale:
                # Guardamos el símbolo y continuamos dentro de su subintervalo.
                chosen = symbol
                low, high = candidate_low, candidate_high
                denominator = next_denominator
                decoded.append(symbol)
                break
        # Si no hay subintervalo compatible, la trama o el modelo son inválidos.
        if chosen is None:
            raise ValueError("La palabra no identifica una secuencia valida")
    # La salida debe coincidir con la secuencia suministrada al codificador.
    return decoded
