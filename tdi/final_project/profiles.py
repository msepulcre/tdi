"""Perfiles PDP de 3GPP TS 36.104, anexo B, tablas B.2-1 y B.2-2.

Adaptación docente: retardos redondeados a la rejilla de símbolo y fases
aleatorias de amplitud fija. La opción móvil añade Doppler por trayecto;
no reproduce el espectro clásico completo ni constituye conformidad LTE/V2X.
"""
import numpy as np

SOURCE_URL = 'https://www.etsi.org/deliver/etsi_TS/136100_136199/136104/10.14.00_60/ts_136104v101400p.pdf'
PROFILES = {
    'EPA': ((0,30,70,90,110,190,410),(0,-1,-2,-3,-8,-17.2,-20.8)),
    'EVA': ((0,30,150,310,370,710,1090,1730,2510),(0,-1.5,-1.4,-3.6,-.6,-9.1,-7,-12,-16.9))}


def profile_paths(name, period_ns):
    if name not in PROFILES or not np.isfinite(period_ns) or period_ns<=0:
        raise ValueError('Perfil o periodo no admitidos')
    delays,powers_db = PROFILES[name]
    powers = 10**(np.array(powers_db)/10)
    powers /= powers.sum()
    indices = np.floor(np.array(delays)/period_ns+.5).astype(int)
    return [{'path':i,'delay_ns':delay,'relative_power_db':power,'mean_power':float(powers[i]),
             'symbol_delay':int(indices[i]),'quantization_error_ns':float(indices[i]*period_ns-delay)}
            for i,(delay,power) in enumerate(zip(delays,powers_db))]


def make_profile(name, period_ns, rng):
    paths = profile_paths(name,period_ns)
    amplitudes = np.sqrt([p['mean_power'] for p in paths])*np.exp(1j*rng.uniform(-np.pi,np.pi,len(paths)))
    indices = np.array([p['symbol_delay'] for p in paths])
    h = np.zeros(int(indices.max())+1,complex)
    np.add.at(h,indices,amplitudes)
    return h,indices,amplitudes,paths
