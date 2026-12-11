"""Ecualización FIR real/compleja; decisores DFE/MLSE específicos de BPSK.

Módulo independiente de las implementaciones del alumnado de otras prácticas.
Un cero en el decisor se asigna a +1. No se normaliza la potencia del canal.
"""
import numpy as np
from scipy.signal import lfilter
from numpy.lib.stride_tricks import sliding_window_view


def vector(values, name="vector"):
    raw = np.asarray(values)
    a = np.asarray(values, dtype=complex if np.iscomplexobj(raw) else float)
    if a.ndim != 1 or a.size == 0 or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} debe ser un vector numérico, finito y no vacío")
    return a


def decide(z):
    if np.iscomplexobj(z):
        raise ValueError('El decisor original sólo admite BPSK real; usar un decisor de constelación para complejos')
    return np.where(np.asarray(z) >= 0, 1.0, -1.0)


def channel(x, h, sigma_w, rng):
    """Convolución causal con estado previo cero; N salidas, sin cola."""
    x, h = vector(x, "x"), vector(h, "h")
    if not np.isfinite(sigma_w) or sigma_w < 0:
        raise ValueError("sigma_w es una desviación típica no negativa")
    noise = rng.normal(0, sigma_w, len(x))
    if np.iscomplexobj(x) or np.iscomplexobj(h):
        noise = (noise + 1j*rng.normal(0, sigma_w, len(x))) / np.sqrt(2)
    return np.convolve(x, h)[:len(x)] + noise


def channel_matrix(h, N, tail=False):
    """Matriz H de K por N. tail=True recoge las L_h-1 muestras de cola."""
    h = vector(h, "h")
    if not isinstance(N, (int, np.integer)) or N < 1:
        raise ValueError("N debe ser un entero positivo")
    K = N + (len(h)-1 if tail else 0)
    H = np.zeros((K, N), dtype=h.dtype)
    for n in range(K):
        for k in range(N):
            if 0 <= n-k < len(h):
                H[n, k] = h[n-k]
    return H


def fir_zf(h, M, D=0):
    """ZF triangular truncado: impone las primeras M condiciones, no toda h*g."""
    h = vector(h, "h")
    if M < 1 or int(M) != M or int(D) != D or not 0 <= D < M or h[0] == 0:
        raise ValueError("ZF requiere M entero positivo, 0<=D<M y h[0] distinto de cero")
    target = np.eye(M)[D]
    return np.linalg.solve(channel_matrix(h, M), target)


def recursive_zf(y, h):
    """Inversa causal exacta de un canal de dos coeficientes, en reposo previo."""
    y, h = vector(y, "y"), vector(h, "h")
    if len(h) != 2 or h[0] == 0 or abs(h[1]/h[0]) >= 1:
        raise ValueError("La inversa recursiva estable requiere dos pesos y |h[1]/h[0]|<1")
    return lfilter([1/h[0]], [1, h[1]/h[0]], y)


def wiener(h, M, D, sigma_w2, sigma_x2=1.0):
    """Resuelve R g = p_D para símbolos blancos de media cero.

    D puede alcanzar M+L_h-2: no se confunde con la restricción D<M del ZF.
    Devuelve pesos, R y p_D, para poder inspeccionar las ecuaciones.
    """
    h = vector(h, "h")
    if M < 1 or int(M) != M or int(D) != D or not 0 <= D <= M+len(h)-2:
        raise ValueError("Wiener requiere M positivo y 0<=D<=M+L_h-2")
    if not np.all(np.isfinite([sigma_w2, sigma_x2])) or sigma_w2 < 0 or sigma_x2 <= 0:
        raise ValueError("Varianza de ruido no negativa y potencia de símbolos positiva")
    # C g = h*g: cada columna contiene una copia desplazada del canal.
    C = channel_matrix(h, M, tail=True)
    R = sigma_x2 * C.conj().T @ C + sigma_w2 * np.eye(M)
    p_D = sigma_x2 * C[D].conj()
    return np.linalg.solve(R, p_D), R, p_D


def mse_components(h, g, D, sigma_w2):
    """Para potencia de símbolos 1: desajuste, ISI residual, ruido, suma."""
    c = np.convolve(vector(h, "h"), vector(g, "g"))
    if not 0 <= D < len(c):
        raise ValueError("D fuera de la respuesta conjunta")
    gain = float(abs(1-c[D])**2)
    isi = float(np.sum(abs(np.delete(c, D))**2))
    noise = float(sigma_w2*np.vdot(g, g).real)
    return dict(gain_mismatch=gain, residual_isi=isi,
                filtered_noise=noise, mse_theory=gain+isi+noise)


def windows(y, x, M, D):
    """Filas u[n]^T=(y[n],...,y[n-M+1]); devuelve U, d=x[n-D], n."""
    y, x = vector(y, "y"), vector(x, "x")
    if len(y) != len(x) or M < 1 or int(M) != M or int(D) != D or D < 0:
        raise ValueError("Tamaños incompatibles, M positivo y D no negativo")
    start = max(M-1, D)
    if start >= len(y):
        raise ValueError("No quedan ventanas válidas")
    n = np.arange(start, len(y))
    U = sliding_window_view(y, M)[start-(M-1):, ::-1]
    return U, x[n-D], n


def fit_ls(U, d):
    U, d = np.asarray(U), vector(d, "d")
    if U.ndim != 2 or len(U) != len(d) or not np.all(np.isfinite(U)):
        raise ValueError("U y d deben ser compatibles y finitos")
    g, _, rank, _ = np.linalg.lstsq(U, d, rcond=None)
    if rank < U.shape[1]:
        raise ValueError("Los pilotos no permiten identificar todos los pesos")
    return g


def adapt(U, d, step, initial=None, normalized=False):
    """Predice ANTES de actualizar. Divergencia explícita, sin descartar tiradas.

    LMS: g <- g + mu*e*u.
    """
    U, d = np.asarray(U), vector(d, "d")
    if U.ndim != 2 or len(U) != len(d) or not np.all(np.isfinite(U)):
        raise ValueError("U y d deben ser compatibles")
    if not np.isfinite(step) or step <= 0:
        raise ValueError("El paso debe ser positivo y finito")
    dtype = np.result_type(U.dtype, d.dtype, float)
    g = np.zeros(U.shape[1], dtype=dtype) if initial is None else np.asarray(initial, dtype=dtype).copy()
    if g.shape != (U.shape[1],) or not np.all(np.isfinite(g)):
        raise ValueError('initial debe tener un coeficiente finito por columna')
    errors = np.full(len(U), np.nan, dtype=dtype)
    history = np.full((len(U), U.shape[1]), np.nan, dtype=dtype)
    divergence = None
    for i, (u, desired) in enumerate(zip(U, d)):
        e = desired - g @ u
        rate = step / (1e-12 + np.vdot(u,u).real) if normalized else step
        candidate = g + rate*e*u.conj()
        if not np.all(np.isfinite(candidate)) or np.linalg.norm(candidate) > 1e3:
            divergence = i
            break
        errors[i], history[i] = e, candidate
        g = candidate
    return g, errors, history, divergence


def dfe(y, a, previous=0.0, force_at=-1):
    """h=(1,a). Resta la decisión previa; force_at invierte UNA decisión."""
    y = vector(y, "y")
    if not np.isfinite(a) or previous not in (-1., 0., 1.):
        raise ValueError("Eco finito y estado inicial 0 o un símbolo BPSK")
    z, estimates = np.empty(len(y)), np.empty(len(y))
    for n, value in enumerate(y):
        z[n] = value-a*previous
        estimates[n] = decide(z[n])
        if n == force_at:
            estimates[n] *= -1
        previous = estimates[n]
    return z, estimates


def mlse(y, a, previous=0.0):
    """Viterbi exacto para h=(1,a); sin cola ni estado final impuesto.

    y puede contener varias tramas por filas. Recupera todo el bloque.
    """
    if np.iscomplexobj(y) or np.iscomplexobj(a):
        raise ValueError('Este MLSE es específico del canal BPSK real de dos taps')
    y = np.asarray(y, float)
    single = y.ndim == 1
    if single:
        y = y[None, :]
    if y.ndim != 2 or y.shape[1] == 0 or not np.all(np.isfinite(y)):
        raise ValueError("Observaciones finitas, una trama o matriz de tramas")
    if not np.isfinite(a) or previous not in (-1., 0., 1.):
        raise ValueError("Modelo o estado inicial inválido")
    levels = np.array([-1., 1.])
    paths = np.zeros((*y.shape, 2), dtype=np.int8)
    costs = (y[:, 0, None]-levels-a*previous)**2
    for n in range(1, y.shape[1]):
        # Ejes: trama, estado anterior, símbolo candidato.
        branch = (y[:, n, None, None]-levels[None, None, :]-a*levels[None, :, None])**2
        candidates = costs[:, :, None] + branch
        paths[:, n] = candidates.argmin(axis=1)
        costs = candidates.min(axis=1)
    state = costs.argmin(axis=1)
    rows = np.arange(len(y))
    best_cost = costs[rows, state]
    decoded = np.empty(y.shape)
    for n in range(y.shape[1]-1, -1, -1):
        decoded[:, n] = levels[state]
        state = paths[rows, n, state]
    return (decoded[0], float(best_cost[0])) if single else (decoded, best_cost)
