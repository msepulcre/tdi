"""LZ77 didáctico: literales y referencias (distancia,longitud), sin Huffman.

Formato: 0 + byte literal, o 1 + distancia uint16 + longitud uint16 (big endian).
Las referencias pueden solaparse con su salida, como en la repetición de 'aaaa'.
"""
import struct


def lz77_encode(data: bytes, window=255) -> bytes:
    if not isinstance(data,bytes) or type(window) is not int or not 1<=window<=65535:
        raise ValueError('Se requieren bytes y ventana entre 1 y 65535')
    output = bytearray()
    i = 0
    while i<len(data):
        best, distance = 0,0
        start = max(0,i-window)
        position = data.find(data[i:i+3],start,i) if i+3<=len(data) else -1
        while position >= 0:
            length = 3
            while i+length<len(data) and length<65535 and data[position+length]==data[i+length]:
                length += 1
            if length>best:
                best,distance = length,i-position
            position = data.find(data[i:i+3],position+1,i)
        if best>=3:
            output.append(1)
            output.extend(struct.pack('!HH',distance,best))
            i += best
        else:
            output.extend((0,data[i]))
            i += 1
    return bytes(output)


def lz77_decode(encoded: bytes, max_output=262144) -> bytes:
    output = bytearray()
    i = 0
    while i<len(encoded):
        tag = encoded[i]
        i += 1
        if tag==0 and i<len(encoded):
            output.append(encoded[i])
            i += 1
        elif tag==1 and i+4<=len(encoded):
            distance,length = struct.unpack('!HH',encoded[i:i+4])
            i += 4
            if distance<1 or distance>len(output) or length<3 or len(output)+length>max_output:
                raise ValueError('Referencia LZ77 inválida')
            for _ in range(length):
                output.append(output[-distance])
        else:
            raise ValueError('Token LZ77 inválido o incompleto')
        if len(output)>max_output:
            raise ValueError('Salida LZ77 excesiva')
    return bytes(output)
