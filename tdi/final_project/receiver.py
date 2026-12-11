"""Entrenamiento sólo con pilotos conocidos; nunca con etiquetas de datos."""
import numpy as np
from tdi.channel_equalization import fit_ls, adapt, wiener


def receive_chunk(channel, data_symbols, config, pilot_rng, initial=None):
    m,d = config.equalizer_length,config.delay
    memory = config.channel_memory
    guard = max(16,m+memory+d)
    p = config.pilot_symbols
    pilots = (pilot_rng.choice([-1.,1.],p)+1j*pilot_rng.choice([-1.,1.],p))/np.sqrt(2)
    transmitted = np.r_[np.zeros(guard),pilots,data_symbols,np.zeros(guard)]
    received = channel.transmit(transmitted)
    # Modelo FIR + offset por LS. El interior de los datos no interviene.
    indices = np.arange(guard+memory-1,guard+p)
    X = np.column_stack([transmitted[indices-k] for k in range(memory)]+[np.ones(len(indices))])
    coefficients = np.linalg.lstsq(X,received[indices],rcond=None)[0]
    h_est,b_est = coefficients[:-1],coefficients[-1]
    centered = received-b_est
    train_indices = np.arange(guard+max(m-1,d),guard+p)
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
    else:
        # Referencia de canal conocido. Inaccesible a escenarios ocultos.
        g,_,_ = wiener(channel.h,m,d,channel.noise_power)
        pilot_errors = targets-U@g
    data_indices = guard+p+np.arange(len(data_symbols))+d
    V = np.column_stack([centered[data_indices-k] for k in range(m)])
    equalized = V@g
    if divergence:
        equalized[:] = 0
    return {'equalized':equalized,'received':received[guard+p:guard+p+len(data_symbols)],
            'weights':g,'pilot_errors':pilot_errors,'estimated_taps':h_est,
            'estimated_offset':b_est,'uses':len(transmitted),'pilots':p,'guards':2*guard,
            'diverged':divergence,'clock_end':channel.clock}
