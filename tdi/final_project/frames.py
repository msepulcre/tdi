"""Paquetes autocontenidos con metadatos de fuente y CRC32.

El simulador asume sincronización y límites de trama conocidos. Los metadatos
de compresión sí viajan por el canal, protegidos junto al resto del paquete.
"""
import struct
import zlib
import numpy as np
from tdi.source_coding import (huffman_build,huffman_encode,huffman_decode,
                               arithmetic_encode,arithmetic_decode)
from tdi.source_coding.lz77 import lz77_encode,lz77_decode

HEADER = struct.Struct('!4sBHHI')
CODECS = ('none','huffman','arithmetic','lz77')


def bits_to_bytes(bits):
    return np.packbits(np.asarray(bits,dtype=np.uint8)).tobytes()


def bytes_to_bits(data):
    return np.unpackbits(np.frombuffer(data,dtype=np.uint8))


def encode_frame(data, codec, window=255):
    meta = b''
    if codec in ('none','lz77'):
        payload = data if codec=='none' else lz77_encode(data,window)
        length = 8*len(payload)
    else:
        values,counts = np.unique(np.frombuffer(data,dtype=np.uint8),return_counts=True)
        probabilities = (counts/counts.sum()).tolist()
        lookup = {int(v):i for i,v in enumerate(values)}
        sequence = [lookup[v] for v in data]
        meta = b''.join(struct.pack('!BH',int(v),int(c)) for v,c in zip(values,counts))
        word = (huffman_encode(sequence,huffman_build(probabilities)) if codec=='huffman'
                else arithmetic_encode(sequence,probabilities))
        length = len(word)
        payload = bits_to_bytes(np.fromiter((int(c) for c in word),dtype=np.uint8))
    header = HEADER.pack(b'TDI1',CODECS.index(codec),len(data),len(meta),length)
    body = header+meta+payload
    return body+struct.pack('!I',zlib.crc32(body))


def decode_frame(frame, max_output):
    """Devuelve (bytes o None, CRC correcto). No usa el original para reparar."""
    if len(frame)<HEADER.size+4:
        return None,False
    crc_ok = zlib.crc32(frame[:-4]) == struct.unpack('!I',frame[-4:])[0]
    try:
        magic,identifier,n,meta_length,bit_length = HEADER.unpack(frame[:HEADER.size])
        if magic!=b'TDI1' or identifier>=len(CODECS) or not 1<=n<=max_output:
            raise ValueError('Cabecera inválida')
        if HEADER.size+meta_length+(bit_length+7)//8+4 != len(frame):
            raise ValueError('Longitudes de paquete inválidas')
        codec = CODECS[identifier]
        meta = frame[HEADER.size:HEADER.size+meta_length]
        payload = frame[HEADER.size+meta_length:-4]
        if codec=='none':
            result = payload
        elif codec=='lz77':
            result = lz77_decode(payload,n)
        else:
            if not meta or len(meta)%3 or len(meta)>768:
                raise ValueError('Modelo de fuente inválido')
            entries = list(struct.iter_unpack('!BH',meta))
            values,counts = zip(*entries)
            if len(set(values))!=len(values) or min(counts)<=0 or sum(counts)!=n:
                raise ValueError('Frecuencias inválidas')
            probabilities = [c/n for c in counts]
            word = ''.join(str(int(v)) for v in bytes_to_bits(payload)[:bit_length])
            decoded = (huffman_decode(word,huffman_build(probabilities)) if codec=='huffman'
                       else arithmetic_decode(word,probabilities,n))
            result = bytes(values[v] for v in decoded)
        if len(result)!=n:
            raise ValueError('Tamaño de fuente reconstruida incorrecto')
        return result,crc_ok
    except (ValueError,IndexError,KeyError,OverflowError,struct.error):
        return None,crc_ok
