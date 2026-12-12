"""Reed–Solomon acortado sobre GF(256), con un símbolo por byte."""

from functools import lru_cache

from reedsolo import RSCodec, ReedSolomonError


@lru_cache(maxsize=63)
def _codec(parity_bytes):
    return RSCodec(nsym=parity_bytes, nsize=255)


def encode(data, parity_bytes):
    """Protege bloques de hasta 255 − parity_bytes sin rellenar el último."""
    return bytes(_codec(parity_bytes).encode(data))


def decode(data, parity_bytes):
    """Devuelve los bytes sistemáticos recuperados y un indicador de fallo."""
    codec = _codec(parity_bytes)
    restored = bytearray()
    failed = False
    for start in range(0, len(data), 255):
        word = data[start:start + 255]
        try:
            restored.extend(codec.decode(word)[0])
        except ReedSolomonError:
            # Se conserva la longitud para medir la BER y mostrar el intento.
            restored.extend(word[:-parity_bytes])
            failed = True
    return bytes(restored), failed
