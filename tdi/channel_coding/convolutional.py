"""Convolucional 1/2 y Viterbi NumPy con estado inicial cero.

Generadores: bit actual primero; salidas alternadas G1,G2. Se decide un bit
tras D etapas (N-D+1 bits). Historias empaquetadas en enteros evitan recorrer
D etapas en Python por bit. FECConv se conserva como referencia independiente.
"""
from functools import lru_cache
import numpy as np
from tdi.digital_link import _binary_vector


def _check_generators(generators):
    if not isinstance(generators, tuple) or len(generators) != 2:
        raise ValueError('generators debe ser una tupla (G1,G2)')
    if not all(isinstance(g, str) for g in generators):
        raise ValueError('Los generadores deben ser cadenas binarias')
    length = len(generators[0])
    if not 2 <= length <= 13 or any(len(g) != length or set(g)-{'0','1'}
                                   or g[0] != '1' for g in generators):
        raise ValueError('Generadores binarios de igual longitud 2<=L<=13, bit actual incluido')
    return length


def convolutional_encode(bits, generators):
    length = _check_generators(generators)
    information = _binary_vector(bits, 'bits')
    encoded = np.zeros(2 * information.size, dtype=np.uint8)
    for output, generator in enumerate(generators):
        stream = encoded[output::2]
        for delay in range(min(length, information.size)):
            if generator[delay] == '1':
                stream[delay:] ^= information[:information.size-delay]
    return encoded


@lru_cache(maxsize=32)
def _trellis(generators):
    length = _check_generators(generators)
    states = np.arange(1 << (length-1))
    first = (states & ((1 << (length-2))-1)) << 1
    second = first | 1
    input_bit = states >> (length-2)
    outputs = []
    for previous in (first, second):
        register = (input_bit << (length-1)) | previous
        pair = np.zeros((len(states), 2), dtype=np.uint8)
        for output, generator in enumerate(generators):
            for delay, tap in enumerate(generator):
                if tap == '1':
                    pair[:, output] ^= ((register >> (length-1-delay)) & 1).astype(np.uint8)
        outputs.append(pair)
    return first, second, input_bit, outputs[0], outputs[1]


def _decode(values, generators, decision_depth, hard):
    first, second, input_bit, out0, out1 = _trellis(generators)
    received = np.asarray(values, dtype=float)
    if received.ndim != 1 or received.size == 0 or received.size % 2 or not np.all(np.isfinite(received)):
        raise ValueError('Se requiere un vector finito, no vacío y de longitud par')
    n = received.size // 2
    depth = decision_depth
    if not isinstance(depth, int) or isinstance(depth, bool) or not 1 <= depth <= n:
        raise ValueError('decision_depth debe ser entero y estar entre 1 y N')
    metrics = np.full(len(first), np.inf)
    metrics[0] = 0
    dtype = np.uint64 if depth <= 63 else object
    paths = np.zeros(len(first), dtype=dtype)
    inputs = input_bit.astype(dtype)
    mask = (1 << depth)-1
    result = np.empty(n-depth+1, dtype=np.uint8)
    if hard:
        pairs = np.array([[0,0],[0,1],[1,0],[1,1]])
        distances0 = np.count_nonzero(pairs[:,None,:] != out0[None,:,:], axis=2)
        distances1 = np.count_nonzero(pairs[:,None,:] != out1[None,:,:], axis=2)
    for t, pair in enumerate(received.reshape(-1,2)):
        if hard:
            index = int(2*pair[0]+pair[1])
            d0, d1 = distances0[index], distances1[index]
        else:
            d0 = np.sum((out0-pair)**2, axis=1)
            d1 = np.sum((out1-pair)**2, axis=1)
        a, b = metrics[first]+d0, metrics[second]+d1
        choose_second = b < a
        previous = np.where(choose_second, second, first)
        metrics = np.minimum(a,b)
        metrics -= metrics.min()
        paths = ((paths[previous] << 1) | inputs) & mask
        if t >= depth-1:
            result[t-depth+1] = (int(paths[np.argmin(metrics)]) >> (depth-1)) & 1
    return result


def convolutional_decode(values, generators, decision_depth):
    """Decisión dura; devuelve N-D+1 bits, sin descartar bits iniciales."""
    return _decode(_binary_vector(values, 'values'), generators, decision_depth, True)


def convolutional_decode_unquantized(values, generators, decision_depth):
    """Métrica euclídea: bit 0 -> 0, bit 1 -> 1; borrado -> 0.5.

    Admite observaciones fuera de [0,1] por ruido gaussiano sin recorte.
    """
    return _decode(values, generators, decision_depth, False)


def convolutional_decode_soft(values, generators, decision_depth, quant_level):
    """Decisión blanda cuantificada: 0 -> bit 0, 2**q-1 -> bit 1."""
    if not isinstance(quant_level, int) or isinstance(quant_level, bool) or not 1 <= quant_level <= 8:
        raise ValueError('quant_level debe ser entero entre 1 y 8')
    received = np.asarray(values, dtype=float)
    maximum = 2**quant_level-1
    if np.any((received < 0) | (received > maximum)):
        raise ValueError('Niveles blandos fuera del rango de cuantificación')
    return _decode(received/maximum, generators, decision_depth, False)


def convolutional_decode_llr(values, generators, decision_depth):
    """Viterbi de métricas de bit LLR=log P(1)/P(0).

    v=(1+LLR)/2 hace c(bit0)-c(bit1)=LLR con la métrica cuadrática existente.
    El término común por observación no afecta al camino óptimo.
    """
    llr = np.asarray(values,dtype=float)
    if llr.ndim!=1 or not np.all(np.isfinite(llr)):
        raise ValueError('LLR debe ser un vector finito')
    return _decode((1+np.clip(llr,-50,50))/2,generators,decision_depth,False)
