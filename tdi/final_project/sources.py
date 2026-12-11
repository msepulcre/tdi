"""Fuentes reproducibles: bytes de texto o píxeles grises, sin contenedor corrupto."""
from dataclasses import dataclass
import hashlib
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Source:
    data: bytes
    kind: str = 'text'
    shape: tuple = ()
    name: str = 'texto'

    def __post_init__(self):
        if not isinstance(self.data,bytes) or not 1 <= len(self.data) <= 262144:
            raise ValueError('La fuente debe contener entre 1 y 262144 bytes')
        if self.kind not in ('text','image','binary'):
            raise ValueError('Tipo de fuente inválido')
        if self.kind=='image' and (len(self.shape)!=2 or any(type(v) is not int or v<1 for v in self.shape)
                                   or self.shape[0]*self.shape[1]!=len(self.data)):
            raise ValueError('Dimensiones de imagen incompatibles')

    def metadata(self):
        return {'kind':self.kind,'shape':self.shape,'name':self.name,'bytes':len(self.data),
                'sha256':hashlib.sha256(self.data).hexdigest()}


def text_source(text):
    return Source(text.encode('utf-8'),name='texto UTF-8')


def image_source(image):
    a = np.asarray(image.convert('L') if isinstance(image,Image.Image) else image)
    if a.ndim!=2 or a.dtype!=np.uint8:
        raise ValueError('La imagen debe ser una matriz uint8 de escala de grises')
    return Source(a.tobytes(),'image',tuple(a.shape),'imagen gris')


def demo_text():
    return text_source('En un lugar de la Mancha, de cuyo nombre no quiero acordarme, '
                       'no ha mucho tiempo que vivia un hidalgo de los de lanza en astillero, '
                       'adarga antigua, rocin flaco y galgo corredor.\n')


def demo_image(size=64):
    y,x = np.indices((size,size))
    a = ((x*4 + y*2) % 256).astype(np.uint8)
    a[(x-size*.5)**2+(y-size*.5)**2 < (size*.22)**2] = 220
    a[:size//4,:size//2] = 30
    return image_source(a)
