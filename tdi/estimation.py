"""Estimación y detección en un canal BPSK real sin memoria.

Funciones completas y reutilizables. Convención: bit 0 -> -1; bit 1 -> +1.
Los generadores aleatorios los proporciona quien llama; no se altera la semilla global.
"""
import numpy as np
from scipy.stats import norm


def simulate_channel(symbols, h, b, sigma, rng):
    """Observa y=h*x+b+w; sigma es desviación típica, no varianza."""
    x = np.asarray(symbols, dtype=float)
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite([h, b, sigma])) or sigma <= 0:
        raise ValueError("Símbolos y parámetros finitos; sigma debe ser positivo")
    return h * x + b + rng.normal(0.0, sigma, size=x.shape)


def estimate_channel(pilots, observations):
    """LS conjunto de h y b. Filas de observations = calibraciones independientes.

    Devuelve h_hat, b_hat y varianza residual con N-2 grados de libertad.
    Con pilotos constantes no se pueden identificar ambos parámetros.
    """
    x, y = np.asarray(pilots, float), np.asarray(observations, float)
    if x.ndim != 1 or len(x) < 3 or y.ndim not in (1, 2) or y.shape[-1] != len(x):
        raise ValueError("Se necesitan al menos tres pilotos y observaciones compatibles")
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("Los datos deben ser finitos")
    design = np.column_stack([x, np.ones(len(x))])
    if np.linalg.matrix_rank(design) < 2:
        raise ValueError("Pilotos constantes: no se pueden separar ganancia y desplazamiento")
    # lstsq evita invertir explícitamente la matriz de información.
    fit = np.linalg.lstsq(design, y.T, rcond=None)[0]
    h_hat, b_hat = fit[0], fit[1]
    residual = y - np.expand_dims(h_hat, -1) * x - np.expand_dims(b_hat, -1)
    return h_hat, b_hat, np.sum(residual**2, axis=-1) / (len(x) - 2)


def gaussian_estimate(measurement, measurement_variance, prior_mean, prior_variance):
    """Media y varianza posterior para medida escalar gaussiana independiente.

    measurement puede ser la media de N pilotos +1, con varianza sigma**2/N.
    En este modelo la media posterior coincide con MAP, MMSE y LMMSE.
    """
    if not np.all(np.isfinite([measurement_variance, prior_mean, prior_variance])):
        raise ValueError("Los parámetros deben ser finitos")
    if measurement_variance <= 0 or prior_variance <= 0:
        raise ValueError("Las dos varianzas deben ser positivas")
    z = np.asarray(measurement, float)
    if not np.all(np.isfinite(z)):
        raise ValueError("La medida debe ser finita")
    weight = prior_variance / (prior_variance + measurement_variance)
    return prior_mean + weight * (z - prior_mean), (1 - weight) * prior_variance


def decision_threshold(h, b, noise_variance, probability_plus=0.5):
    """Umbral MAP con costes iguales; para ML usar probability_plus=0.5.

    h puede ser un vector de estimaciones no nulas. Si h<0 se invierte la
    desigualdad al decidir; detect_symbols se ocupa de ello.
    """
    h, b, v = np.asarray(h, float), np.asarray(b, float), np.asarray(noise_variance, float)
    if not 0 < probability_plus < 1 or np.any(h == 0) or np.any(v <= 0):
        raise ValueError("Se requiere h no nulo, varianza positiva y probabilidad entre 0 y 1")
    if not all(np.all(np.isfinite(a)) for a in (h, b, v)):
        raise ValueError("Los parámetros deben ser finitos")
    return b + v / (2 * h) * np.log((1 - probability_plus) / probability_plus)


def detect_symbols(observations, threshold, h=1.0):
    """Devuelve símbolos -1/+1. threshold y h pueden tener una columna por trama."""
    return np.where(np.asarray(h) * (np.asarray(observations) - threshold) > 0, 1.0, -1.0)


def conditional_rates(threshold, h, b, sigma, direction=1.0):
    """P(- decide + | x=-1) y P(decide - | x=+1), no errores conjuntos."""
    if sigma <= 0 or not np.all(np.isfinite([h, b, sigma])):
        raise ValueError("sigma positivo y parámetros finitos")
    t = np.asarray(threshold)
    error_minus = norm.sf((t - (b - h)) / sigma)
    error_plus = norm.cdf((t - (b + h)) / sigma)
    return (np.where(np.asarray(direction) >= 0, error_minus, 1 - error_minus),
            np.where(np.asarray(direction) >= 0, error_plus, 1 - error_plus))


def theoretical_ber(threshold, h, b, sigma, probability_plus, direction=1.0):
    """BER poblacional para umbral fijo o colección de umbrales."""
    e_minus, e_plus = conditional_rates(threshold, h, b, sigma, direction)
    return (1 - probability_plus) * e_minus + probability_plus * e_plus
