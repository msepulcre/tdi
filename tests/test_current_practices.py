"""Prácticas vigentes 3/4: referencias analíticas y casos cortos independientes."""
import numpy as np
import pytest
from tdi.estimation import estimate_channel, decision_threshold, detect_symbols
from tdi.channel_equalization import channel, windows, fit_ls, wiener, adapt, mlse


def test_affine_parameters_are_identified_without_noise():
    x = np.array([1.,-1.,1.,-1.,1.,-1.])
    gain,offset,variance = estimate_channel(x, -.7*x+.25)
    assert gain == pytest.approx(-.7)
    assert offset == pytest.approx(.25)
    assert variance == pytest.approx(0,abs=1e-28)


def test_negative_gain_decision():
    x = np.array([-1.,1.,-1.,1.])
    threshold = decision_threshold(-.8,.3,.2)
    assert np.array_equal(detect_symbols(-.8*x+.3,threshold,-.8),x)


def test_channel_and_ls_alignment():
    rng = np.random.default_rng(77)
    x = rng.choice([-1.,1.],size=40)
    y = channel(x,[1.,.5],0,rng)
    expected = x.copy()
    expected[1:] += .5*x[:-1]
    assert np.allclose(y,expected)
    U,d,indices = windows(y,x,3,1)
    assert np.array_equal(d,x[indices-1])
    g = fit_ls(U,d)
    assert np.allclose(U.T@(d-U@g),0,atol=1e-12)


def test_wiener_scalar_and_lms_first_update():
    g,_,_ = wiener([2.],1,0,.5)
    assert g[0] == pytest.approx(2/4.5)
    fitted,errors,history,diverged = adapt([[2.]], [3.], .1)
    assert errors[0] == 3
    assert fitted[0] == pytest.approx(.6)
    assert diverged is None


def test_mlse_beats_or_equals_actual_sequence_cost():
    rng = np.random.default_rng(78)
    x = rng.choice([-1.,1.],size=12)
    y = channel(x,[1.,.6],.3,rng)
    decoded,cost = mlse(y,.6)
    def metric(z):
        return np.sum((y-z-.6*np.r_[0,z[:-1]])**2)
    assert cost == pytest.approx(metric(decoded))
    assert cost <= metric(x)+1e-12
