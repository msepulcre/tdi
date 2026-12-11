"""Oráculos independientes: codificador escalar y búsqueda exhaustiva."""
import itertools
import numpy as np
import pytest
from sk_dsp_comm.fec_conv import FECConv
from tdi.channel_coding.convolutional import (
    convolutional_encode, convolutional_decode, convolutional_decode_soft,
    convolutional_decode_unquantized)


def scalar_encode(sequence, generators):
    memory = [0] * (len(generators[0])-1)
    result = []
    for bit in sequence:
        register = [int(bit)] + memory
        for g in generators:
            result.append(sum(a*int(b) for a,b in zip(register,g)) % 2)
        memory = register[:-1]
    return np.array(result, dtype=np.uint8)


@pytest.mark.parametrize('generators', [('11','10'),('111','101'),('1011011','1111001')])
def test_encoder_exhaustive_and_library(generators):
    for n in range(1,7):
        for sequence in itertools.product((0,1), repeat=n):
            bits = np.array(sequence)
            actual = convolutional_encode(bits, generators)
            assert np.array_equal(actual, scalar_encode(bits, generators))
            reference = FECConv(generators, Depth=1).conv_encoder(bits, '0'*(len(generators[0])-1))[0]
            assert np.array_equal(actual, reference)


@pytest.mark.parametrize('generators', [('111','101'),('1011011','1111001')])
def test_noiseless_depths_and_short_frames(generators):
    bits = np.random.default_rng(44).integers(0,2,100)
    for n in (1,2,5,20,100):
        encoded = scalar_encode(bits[:n], generators)
        for depth in sorted({1,n,min(15,n),min(64,n)}):
            result = convolutional_decode(encoded, generators, depth)
            assert np.array_equal(result, bits[:n-depth+1])
            assert np.array_equal(convolutional_decode_soft(encoded*7, generators, depth,3), result)


@pytest.mark.parametrize('generators', [('111','101'),('1011011','1111001')])
def test_full_depth_matches_exhaustive_ml_with_noise(generators):
    n = 7
    candidates = np.array(list(itertools.product((0,1), repeat=n)))
    words = np.array([scalar_encode(x,generators) for x in candidates])
    rng = np.random.default_rng(45)
    for _ in range(25):
        observations = rng.normal(.5,.8,2*n)
        distances = np.sum((words-observations)**2, axis=1)
        best = candidates[np.argmin(distances),0]
        assert convolutional_decode_unquantized(observations,generators,n)[0] == best
        hard = (observations > .5).astype(np.uint8)
        costs = np.count_nonzero(words != hard,axis=1)
        allowed = candidates[costs == costs.min(),0]
        assert convolutional_decode(hard,generators,n)[0] in allowed


def test_single_error_and_frame_state_reset():
    g = ('1011011','1111001')
    bits = np.random.default_rng(46).integers(0,2,300)
    noisy = scalar_encode(bits,g)
    noisy[130] ^= 1
    assert np.array_equal(convolutional_decode(noisy,g,35),bits[:266])
    assert np.array_equal(convolutional_decode(scalar_encode(bits,g),g,35),bits[:266])


@pytest.mark.parametrize('values', [[0,1,1],[0,np.nan],[0,np.inf],[]])
def test_soft_invalid_observations(values):
    with pytest.raises(ValueError):
        convolutional_decode_unquantized(values,('111','101'),1)
