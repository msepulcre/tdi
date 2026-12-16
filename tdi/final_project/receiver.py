"""Entrenamiento sólo con pilotos conocidos; nunca con etiquetas de datos."""
import numpy as np
from tdi.channel_equalization import fit_ls, adapt, wiener, channel_matrix
from .modulation import constellation


def fit_channel(design, observations, method='ls', regularization=.1):
    """LS o ridge complejo: penaliza taps, no el offset (última columna).

    La potencia residual es un proxy de ruido/modelado; con ridge también
    contiene sesgo de regularización. No usa el valor verdadero del canal.
    """
    design,observations = np.asarray(design,complex),np.asarray(observations,complex)
    if (design.ndim!=2 or observations.ndim!=1 or len(design)!=len(observations)
            or design.shape[1]<2 or not np.all(np.isfinite(design)) or not np.all(np.isfinite(observations))):
        raise ValueError('Diseño y observaciones deben ser matrices/vectores finitos compatibles')
    if not np.isfinite(regularization) or regularization<0:
        raise ValueError('Regularización no negativa y finita')
    coefficients,_,rank,_ = np.linalg.lstsq(design,observations,rcond=None)
    if rank<design.shape[1]:
        raise ValueError('Los pilotos no identifican el canal y el offset')
    if method=='ridge' and regularization:
        penalty = np.eye(design.shape[1])
        penalty[-1,-1] = 0
        coefficients = np.linalg.solve(design.conj().T@design+regularization*penalty,
                                       design.conj().T@observations)
    elif method not in ('ls','ridge'):
        raise ValueError('Estimador de canal no admitido')
    residual = observations-design@coefficients
    power = max(float(np.mean(abs(residual)**2)),1e-10)
    return coefficients,power


def track_channel(design, observations, clocks, process_ratio, state):
    """Kalman complejo con paseo aleatorio en los taps y offset constante.

    P y Q se expresan en unidades de la varianza de observación (R = 1).
    Los únicos datos de medida son los pilotos conocidos y sus observaciones.
    """
    if state is None:
        coefficients, power = fit_channel(design, observations)
        gram = design.conj().T @ design
        covariance = np.linalg.solve(gram, np.eye(gram.shape[0]))
        return coefficients, power, (coefficients, covariance, clocks[-1])

    coefficients, covariance, previous_clock = state
    process = np.diag([process_ratio] * (design.shape[1] - 1) + [0.])
    for row, observation, clock in zip(design, observations, clocks):
        prediction = covariance + (clock - previous_clock) * process
        cross = prediction @ row.conj()
        innovation_power = 1. + (row @ cross).real
        coefficients = coefficients + (cross / innovation_power) * (observation - row @ coefficients)
        covariance = prediction - np.outer(cross, cross.conj()) / innovation_power
        covariance = (covariance + covariance.conj().T) / 2
        previous_clock = clock
    residual_power = max(float(np.mean(abs(observations - design @ coefficients)**2)), 1e-10)
    return coefficients, residual_power, (coefficients, covariance, previous_clock)


def track_equalizer(windows, weights, config):
    """Decide antes de actualizar y guarda la salida que produjo esa decisión."""
    points, _ = constellation(config.modulation)
    equalized = np.zeros(len(windows), dtype=complex)
    for index, row in enumerate(windows):
        value = row @ weights
        decision = points[np.argmin(abs(value - points)**2)]
        rate = config.step
        if config.equalizer == 'nlms':
            rate /= 1e-12 + np.vdot(row, row).real
        updated = weights + rate * (decision - value) * row.conj()
        if not np.all(np.isfinite(updated)) or np.linalg.norm(updated) > 1e3:
            return equalized, weights, True
        equalized[index] = value
        weights = updated
    return equalized, weights, False


def equalize_dfe(received, pilots, guard, data_length, config):
    """Ajusta ambos filtros y el sesgo con pilotos, y realimenta decisiones en datos."""
    m, d, q = config.equalizer_length, config.delay, config.dfe_feedback_length
    data_start = guard + len(pilots)
    training = np.arange(guard+max(m-1,d+q),data_start)
    previous = training[:,None] - guard - d - np.arange(1,q+1)
    windows = received[training[:,None]-np.arange(m)]
    design = np.column_stack((windows,pilots[previous],np.ones(len(training))))
    targets = pilots[training-guard-d]
    # La solución de norma mínima admite columnas dependientes incluso sin ruido.
    weights = np.linalg.lstsq(design,targets,rcond=None)[0]
    pilot_errors = targets-design@weights

    data = data_start+np.arange(data_length)+d
    equalized = received[data[:,None]-np.arange(m)]@weights[:m] + weights[-1]
    decisions = np.empty(q+data_length,dtype=complex)
    decisions[:q] = pilots[-q:]
    points, _ = constellation(config.modulation)
    feedback = weights[m:m+q][::-1]
    for index in range(data_length):
        equalized[index] += decisions[index:index+q] @ feedback
        decisions[index+q] = points[np.argmin(abs(equalized[index]-points)**2)]
    return equalized,weights,pilot_errors


def receive_chunk(channel, data_symbols, config, pilot_rng, initial=None, *, kalman_state=None):
    m,d = config.equalizer_length,config.delay
    memory = config.channel_memory
    guard = max(16,m+memory+d)
    p = config.pilot_symbols
    pilots = (pilot_rng.choice([-1.,1.],p)+1j*pilot_rng.choice([-1.,1.],p))/np.sqrt(2)
    transmitted = np.r_[np.zeros(guard),pilots,data_symbols,np.zeros(guard)]
    start_clock = channel.clock
    received = channel.transmit(transmitted)
    soft = config.decoder_decision=='soft'
    calibration_start = guard+p-config.calibration_symbols
    train_stop = calibration_start-(m-1) if soft else guard+p
    # Modelo FIR + offset por LS. El interior de los datos no interviene.
    indices = np.arange(guard+memory-1,train_stop)
    X = np.column_stack([transmitted[indices-k] for k in range(memory)]+[np.ones(len(indices))])
    dfe = config.equalizer=='dfe'
    try:
        next_state = kalman_state
        if config.channel_estimator == 'kalman':
            coefficients,model_residual_power,next_state = track_channel(
                X,received[indices],start_clock+indices,config.kalman_process_ratio,kalman_state)
        else:
            coefficients,model_residual_power = fit_channel(X,received[indices],config.channel_estimator,
                                                            config.estimation_regularization)
        if not np.all(np.isfinite(coefficients)) or not np.isfinite(model_residual_power):
            raise ValueError('La estimación del canal no es finita')
    except (ValueError,np.linalg.LinAlgError,FloatingPointError):
        if not dfe:
            raise
        h_est,b_est,model_residual_power = None,None,None
    else:
        h_est,b_est = coefficients[:-1],coefficients[-1]
        kalman_state = next_state

    if not dfe:
        centered = received-b_est
        train_indices = np.arange(guard+max(m-1,d),train_stop)
        U = np.column_stack([centered[train_indices-k] for k in range(m)])
        targets = transmitted[train_indices-d]
    divergence = False
    if config.equalizer=='direct':
        g = np.zeros(m,complex)
        # Sólo se compensa la ganancia instantánea, ignorando los ecos.
        g[d] = 1/h_est[0] if abs(h_est[0])>1e-10 else 0
        pilot_errors = targets-U@g
    elif config.equalizer=='ls':
        g = fit_ls(U,targets)
        pilot_errors = targets-U@g
    elif config.equalizer in ('lms','nlms'):
        g,pilot_errors,_,diverged_at = adapt(U,targets,config.step,initial=initial,
                                           normalized=config.equalizer=='nlms')
        divergence = diverged_at is not None
    elif dfe:
        equalized,g,pilot_errors = equalize_dfe(received,pilots,guard,len(data_symbols),config)
    elif config.equalizer=='estimated_mmse':
        g,_,_ = wiener(h_est,m,d,model_residual_power)
        pilot_errors = targets-U@g
    elif config.equalizer=='zf':
        convolution = channel_matrix(h_est,m,tail=True)
        impulse = np.eye(convolution.shape[0])[d]
        g = np.linalg.lstsq(convolution,impulse,rcond=None)[0]
        pilot_errors = targets-U@g
    else:
        # Referencia de canal conocido. Inaccesible a escenarios ocultos.
        g,_,_ = wiener(channel.h,m,d,channel.noise_power)
        pilot_errors = targets-U@g
    if not dfe:
        data_indices = guard+p+np.arange(len(data_symbols))+d
        V = np.column_stack([centered[data_indices-k] for k in range(m)])
        equalized = V@g
        if config.decision_directed and not divergence:
            equalized,g,divergence = track_equalizer(V,g,config)
    gain,offset,noise_power = 1.+0j,0j,0.
    calibration_failed = False
    if soft:
        cal_indices = np.arange(calibration_start,guard+p)
        C = np.column_stack([centered[cal_indices-k] for k in range(m)])
        targets_cal = transmitted[cal_indices-d]
        design = np.column_stack([targets_cal,np.ones(len(targets_cal))])
        fitted,_,rank,_ = np.linalg.lstsq(design,C@g,rcond=None)
        gain,offset = fitted
        residual = C@g-design@np.array([gain,offset])
        noise_power = max(float(np.vdot(residual,residual).real/(len(residual)-2)),1e-10)
        calibration_failed = rank<2 or abs(gain)<1e-10 or not np.isfinite(noise_power)
        if calibration_failed:
            gain,offset,noise_power = 1.+0j,0j,1.
    if divergence:
        equalized[:] = 0
    return {'equalized':equalized,'received':received[guard+p:guard+p+len(data_symbols)],
            'kalman_state':kalman_state,
            'weights':g,'pilot_errors':pilot_errors,'estimated_taps':h_est,
            'estimated_offset':b_est,'uses':len(transmitted),'pilots':p,'guards':2*guard,
            'diverged':divergence,'clock_end':channel.clock,
            'effective_gain':gain,'effective_offset':offset,'effective_noise_power':noise_power,
            'calibration_symbols':config.calibration_symbols if soft else 0,
            'model_residual_power':model_residual_power,
            'calibration_failed':bool(calibration_failed)}
