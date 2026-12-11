"""Hamming extendido: corrige un bit y detecta dos errores por palabra.

Se reutiliza el Hamming sistemático de la práctica y se añade paridad global.
La comparación con su recodificación identifica un síndrome no nulo sin
depender del orden de columnas interno de FECHamming.
"""
import numpy as np
from tdi.digital_link import _binary_vector
from .block import hamming_parameters,hamming_encode,hamming_decode


def secded_encode(bits, parity_bits=3):
    n,_,_ = hamming_parameters(parity_bits)
    words = hamming_encode(bits,parity_bits).reshape(-1,n)
    parity = np.bitwise_xor.reduce(words,axis=1)
    return np.column_stack([words,parity]).astype(np.uint8).ravel()


def secded_decode(values, parity_bits=3):
    """Devuelve bits y máscara de palabras con error doble detectado.

    No garantiza detección para tres o más errores. Las palabras marcadas se
    rechazan en el enlace aunque el CRC resultase válido.
    """
    n,_,_ = hamming_parameters(parity_bits)
    bits = _binary_vector(values,'values')
    if len(bits)%(n+1):
        raise ValueError('Longitud incompatible con Hamming extendido')
    words = bits.reshape(-1,n+1)
    decoded = hamming_decode(words[:,:n].ravel(),parity_bits)
    canonical = hamming_encode(decoded,parity_bits).reshape(-1,n)
    nonzero_syndrome = np.any(words[:,:n]!=canonical,axis=1)
    parity_error = np.bitwise_xor.reduce(words,axis=1).astype(bool)
    return decoded,nonzero_syndrome & ~parity_error
