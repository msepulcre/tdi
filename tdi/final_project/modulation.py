"""Constelaciones Gray de energía media unitaria y decisor euclídeo."""
import numpy as np
from tdi.digital_link import _binary_vector


def constellation(name):
    if name == 'BPSK':
        points = np.array([-1,1],complex)
    elif name == 'QPSK':
        points = np.array([complex(i,q) for i in (-1,1) for q in (-1,1)])/np.sqrt(2)
    elif name == '16-QAM':
        gray = (-3,-1,3,1)
        points = np.array([complex(i,q) for i in gray for q in gray])/np.sqrt(10)
    else:
        raise ValueError('Modulación no admitida')
    k = int(np.log2(len(points)))
    labels = ((np.arange(len(points))[:,None] >> np.arange(k-1,-1,-1)) & 1).astype(np.uint8)
    return points,labels


def modulate(bits, name):
    bits = _binary_vector(bits,'bits')
    points,labels = constellation(name)
    k = labels.shape[1]
    padding = (-len(bits)) % k
    groups = np.pad(bits,(0,padding)).reshape(-1,k)
    indices = groups @ (1 << np.arange(k-1,-1,-1))
    return points[indices],padding


def demodulate(samples, name):
    z = np.asarray(samples,complex)
    if z.ndim!=1 or not np.all(np.isfinite(z)):
        raise ValueError('Muestras inválidas')
    points,labels = constellation(name)
    indices = np.argmin(abs(z[:,None]-points[None,:])**2,axis=1)
    return labels[indices].ravel()
