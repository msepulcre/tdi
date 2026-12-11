"""Codificación y decodificación de Huffman para símbolos enteros."""

# Una cola de prioridad permite combinar repetidamente los dos pesos menores.
from heapq import heapify, heappop, heappush

# Reutilizamos la comprobación del modelo de fuente.
from tdi.sources import validate_probabilities


def huffman_build(probabilities: list[float]) -> dict[int, str]:
    """Construye un código prefijo óptimo para símbolos independientes."""
    # Evitamos construir un árbol a partir de pesos no probabilísticos.
    validate_probabilities(probabilities)
    # Cada hoja guarda su peso, un orden único para desempates y su palabra.
    active = [(p, symbol, {symbol: ""}) for symbol, p in enumerate(probabilities)]
    # Una fuente de un solo símbolo recibe un bit para conservar palabras no vacías.
    if len(active) == 1:
        return {active[0][1]: "0"}
    # Convertimos la lista en una cola que extrae el elemento de menor peso.
    heapify(active)
    # Los nodos internos usan órdenes superiores a los de todas las hojas.
    next_order = len(probabilities)
    # Cada unión reduce en uno el número de subárboles activos.
    while len(active) > 1:
        # Extraemos los dos subárboles menos probables.
        p_left, _, left = heappop(active)
        p_right, _, right = heappop(active)
        # La rama izquierda añade 0 delante de todas sus palabras.
        merged = {symbol: "0" + word for symbol, word in left.items()}
        # La rama derecha añade 1; así ninguna hoja es prefijo de otra.
        merged.update({symbol: "1" + word for symbol, word in right.items()})
        # El nuevo nodo pesa la suma de ambos subárboles.
        heappush(active, (p_left + p_right, next_order, merged))
        # Un orden nuevo evita comparar diccionarios cuando empatan los pesos.
        next_order += 1
    # El único subárbol restante contiene las palabras de todo el alfabeto.
    codebook = active[0][2]
    return codebook


def huffman_encode(sequence: list[int], codebook: dict[int, str]) -> str:
    """Sustituye cada símbolo por su palabra y concatena los bits."""
    # Capturamos símbolos ausentes para ofrecer un error comprensible.
    try:
        return "".join(codebook[symbol] for symbol in sequence)
    except KeyError as error:
        raise ValueError(f"Simbolo sin palabra de codigo: {error.args[0]}") from error


def huffman_decode(bits: str, codebook: dict[int, str]) -> list[int]:
    """Reconstruye símbolos y rechaza códigos o tramas inválidos."""
    # La trama debe contener exclusivamente dígitos binarios.
    if set(bits) - {"0", "1"}:
        raise ValueError("La entrada debe contener solo ceros y unos")
    # Invertimos el diccionario para buscar el símbolo al completar una palabra.
    inverse = {word: symbol for symbol, word in codebook.items()}
    # La inversión perdería entradas si dos símbolos compartiesen una palabra.
    if len(inverse) != len(codebook) or any(not word for word in inverse):
        raise ValueError("El diccionario de codigo no es valido")
    # Guardamos las palabras para comprobar la propiedad de prefijo.
    words = list(inverse)
    # Si una palabra empieza por otra, la decodificación inmediata sería ambigua.
    if any(a != b and b.startswith(a) for a in words for b in words):
        raise ValueError("El diccionario no es prefijo")

    # Acumulamos los símbolos reconstruidos y la palabra aún incompleta.
    decoded: list[int] = []
    pending = ""
    # Leemos la trama de izquierda a derecha, bit a bit.
    for bit in bits:
        # Ampliamos la palabra parcial con el bit recibido.
        pending += bit
        # Una palabra completa permite emitir su símbolo inmediatamente.
        if pending in inverse:
            decoded.append(inverse[pending])
            pending = ""
        # Si ninguna palabra posible empieza así, la trama está corrupta.
        elif not any(word.startswith(pending) for word in words):
            raise ValueError("La cadena no pertenece al codigo")
    # Una terminación a mitad de palabra indica una trama truncada.
    if pending:
        raise ValueError("La cadena termina con una palabra incompleta")
    # La secuencia original queda recuperada sin conocer su longitud previamente.
    return decoded
