"""Constelaciones Gray de energía media unitaria y decisor euclídeo."""
import numpy as np
from scipy.special import logsumexp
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


def bit_llr(samples, name, noise_power, gain=1., offset=0.):
    """Log P(bit=1|z)/P(bit=0|z), constelación equiprobable y AWGN complejo.

    noise_power=E|w|², no la varianza por componente. Para un ecualizador
    real la aproximación gaussiana se calibra en pilotos reservados.
    """
    z = np.asarray(samples,complex)
    if z.ndim!=1 or not np.all(np.isfinite(z)) or not np.isfinite(gain) or not np.isfinite(offset):
        raise ValueError('Muestras o calibración no finitas')
    if not np.isfinite(noise_power) or noise_power<=0 or abs(gain)<1e-12:
        raise ValueError('Se requiere potencia de ruido positiva y ganancia no nula')
    points,labels = constellation(name)
    likelihood = -abs(z[:,None]-offset-gain*points[None,:])**2/noise_power
    values = np.column_stack([logsumexp(likelihood[:,labels[:,b]==1],axis=1)-
                              logsumexp(likelihood[:,labels[:,b]==0],axis=1)
                              for b in range(labels.shape[1])])
    return np.clip(values,-50.,50.).ravel()


def interleaver_permutation(length, rows):
    """Lee por columnas una matriz de bits por filas, sin transmitir relleno."""
    if type(length) is not int or length<1 or type(rows) is not int or rows<1:
        raise ValueError('Longitud y filas deben ser enteros positivos')
    columns = (length+rows-1)//rows
    matrix = np.full(rows*columns,-1,dtype=int)
    matrix[:length] = np.arange(length)
    perm = matrix.reshape(rows,columns).T.ravel()
    return perm[perm>=0]
