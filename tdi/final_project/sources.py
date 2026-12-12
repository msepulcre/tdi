"""Fuentes reproducibles: texto o píxeles uint8 (gris/RGB), sin contenedor corrupto."""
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
        if self.kind=='image' and (len(self.shape) not in (2,3)
                or any(type(v) is not int or v<1 for v in self.shape)
                or (len(self.shape)==3 and self.shape[2]!=3)
                or int(np.prod(self.shape))!=len(self.data)):
            raise ValueError('Dimensiones de imagen incompatibles')

    def metadata(self):
        return {'kind':self.kind,'shape':self.shape,'name':self.name,'bytes':len(self.data),
                'sha256':hashlib.sha256(self.data).hexdigest()}


def text_source(text):
    return Source(text.encode('utf-8'),name='texto UTF-8')


def image_source(image):
    # Las matrices grises y los ensayos antiguos siguen admitiéndose. Las
    # cargas de PIL se convierten a RGB, incluidas imágenes de paleta/RGBA.
    a = np.asarray(image.convert('RGB') if isinstance(image,Image.Image) else image)
    if a.dtype!=np.uint8 or not (a.ndim==2 or (a.ndim==3 and a.shape[2]==3)):
        raise ValueError('La imagen debe ser una matriz uint8 gris o RGB')
    return Source(a.tobytes(),'image',tuple(a.shape),'imagen RGB' if a.ndim==3 else 'imagen gris')


def demo_text():
    return text_source('En un lugar de la Mancha, de cuyo nombre no quiero acordarme, '
                       'no ha mucho tiempo que vivia un hidalgo de los de lanza en astillero, '
                       'adarga antigua, rocin flaco y galgo corredor.\n')


def demo_image(size=64):
    """Carta RGB sintética: gradientes, zonas uniformes y bordes, sin recursos externos."""
    if type(size) is not int or not 1<=size<=295:
        raise ValueError('Tamaño de ejemplo fuera de [1,295]')
    y,x = np.indices((size,size))
    scale = max(1,size-1)
    a = np.stack((255*x/scale,255*y/scale,255*(1-x/scale)),axis=-1).astype(np.uint8)
    a[(x-size*.55)**2+(y-size*.55)**2 < (size*.23)**2] = (245,190,35)
    a[:size//4,:size//2] = (20,85,180)
    a[3*size//4:,:] = np.where(((x[3*size//4:]//max(1,size//8))%2)[...,None],
                               (235,55,80),(35,180,120))
    return image_source(a)
