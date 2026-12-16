"""Canales equivalentes de banda base. Estado y reloj persisten entre llamadas.

En los escenarios Desconocido, el usuario caracteriza el canal mediante medidas.
"""
import numpy as np
from .profiles import make_profile,SOURCE_URL


CASE_A_CHANNELS = ('reference_case_a','hidden_case_a')
CASE_B_CHANNELS = ('reference_case_b','hidden_case_b')
CASE_C_CHANNELS = ('reference_case_c','hidden_case_c')
CASE_RATES = (1,2,3,4,5)
FIR_REFERENCE_PERIOD_NS = 250.
CASE_A_REFERENCE_TAPS = (.96+.05j, .32-.12j, -.19+.17j, .15+.04j)
CASE_A_HIDDEN_TAPS = (.16+.12j, -.14+.10j, .09-.17j, .91+.12j, .27-.20j, -.15-.07j)
CASE_C_HIDDEN_TAPS = (.22-.18j, .72+.20j, -.33+.30j, .12-.22j, .14+.06j)
CASE_OPERATING_CONDITIONS = {
    **dict.fromkeys(CASE_A_CHANNELS, (250.,10.,4000,8000,'Quijote de prueba')),
    **dict.fromkeys(CASE_B_CHANNELS, (500.,20.,8000,16000,'Imagen de ejemplo')),
    **dict.fromkeys(CASE_C_CHANNELS, (250.,15.,4000,512000,'Telemetría de ejemplo')),
}


def effective_esn0_db(config):
    if config.channel in CASE_OPERATING_CONDITIONS and not config.legacy_case_model:
        reference_period = CASE_OPERATING_CONDITIONS[config.channel][0]
        return config.esn0_db + 10*np.log10(config.symbol_period_ns/reference_period)
    return config.esn0_db


class FIRChannel:
    def __init__(self, config):
        self.config = config
        rng = np.random.default_rng(np.random.SeedSequence([config.seed,931]))
        self.profile = None
        self.paths = None
        self.period_ns = config.symbol_period_ns
        self.mobile_profile = config.channel in ('profile_eva_mobile','hidden_case_b')
        if config.channel.startswith('profile_') or config.channel in (
                'hidden_profile','hidden_case_b','reference_case_b','reference_case_c'):
            self.profile = 'EPA' if config.channel in ('profile_epa','reference_case_c') else 'EVA'
            self.h,self.path_indices,self.amplitudes,self.paths = make_profile(self.profile,self.period_ns,rng)
            doppler = 300. if config.channel=='hidden_case_b' else config.doppler_hz
            self.frequencies = doppler*rng.uniform(-1,1,len(self.amplitudes))
        elif config.channel in (*CASE_A_CHANNELS,'hidden_case_c'):
            taps = {'reference_case_a':CASE_A_REFERENCE_TAPS,'hidden_case_a':CASE_A_HIDDEN_TAPS,
                    'hidden_case_c':CASE_C_HIDDEN_TAPS}[config.channel]
            gains = np.array(taps)
            if config.channel.startswith('hidden'):
                gains *= np.exp(1j*rng.uniform(-.25,.25,len(gains)))
            self.path_delays_ns = FIR_REFERENCE_PERIOD_NS*np.arange(len(gains))
            period = FIR_REFERENCE_PERIOD_NS if config.channel=='hidden_case_c' and config.legacy_case_model else self.period_ns
            indices = np.floor(self.path_delays_ns/period+.5).astype(int)
            self.h = np.zeros(indices[-1]+1,complex)
            np.add.at(self.h,indices,gains)
        elif config.channel.startswith('hidden'):
            self.h = np.array([.85+.22j,.42-.28j,-.17+.12j])
            self.h *= np.exp(1j*rng.uniform(-.2,.2,len(self.h)))
        else:
            self.h = np.array([complex(*p) for p in config.taps])
            if config.channel=='known_flat':
                self.h = self.h[:1]
        self.previous = np.zeros(len(self.h)-1,complex)
        self.clock = 0
        self.rng = np.random.default_rng(np.random.SeedSequence([config.seed,932]))
        self.noise_power = 10**(-effective_esn0_db(config)/10) if config.noise_enabled else 0.

    def public_metadata(self):
        if self.config.channel.startswith('hidden'):
            return {'visibility':'hidden','note':'Canal desconocido para el usuario. Caracterizar con pilotos.'}
        if self.profile:
            return {'visibility':'profile','profile':self.profile,'source':SOURCE_URL,
                    'symbol_period_ns':self.config.symbol_period_ns,'paths':self.paths,
                    'approximation':'Retardos redondeados; fases aleatorias fijas o Doppler por trayecto, sin espectro clásico completo.'}
        if self.config.channel=='reference_case_a':
            return {'visibility':'known','configured_taps':[[tap.real,tap.imag] for tap in CASE_A_REFERENCE_TAPS],
                    'path_delays_ns':self.path_delays_ns.tolist(),'symbol_period_ns':self.period_ns}
        return {'visibility':'known','configured_taps':self.config.taps}

    def advance(self, symbol_periods):
        """Avanza durante retorno/espera sin observar el enlace directo.

        El retorno ACK/NACK es ideal y se contabiliza aparte. El transmisor
        directo permanece en silencio; su memoria FIR se vacía gradualmente.
        No se reinician reloj, fading ni generador de ruido entre intentos.
        """
        if type(symbol_periods) is not int or symbol_periods < 0:
            raise ValueError('El avance debe ser un número entero no negativo')
        memory = len(self.previous)
        if symbol_periods >= memory:
            self.previous[:] = 0
        elif symbol_periods:
            self.previous = np.r_[self.previous[symbol_periods:],np.zeros(symbol_periods,complex)]
        self.clock += symbol_periods

    def transmit(self, symbols):
        x = np.asarray(symbols,complex)
        combined = np.r_[self.previous,x]
        n = self.clock + np.arange(len(x))
        taps = np.broadcast_to(self.h,(len(x),len(self.h))).copy()
        if self.mobile_profile:
            taps[:] = 0
            seconds = n*self.period_ns*1e-9
            for k,amplitude,frequency in zip(self.path_indices,self.amplitudes,self.frequencies):
                taps[:,k] += amplitude*np.exp(2j*np.pi*frequency*seconds)
        elif self.config.channel=='hidden_slow':
            taps *= np.exp(1j*(.7*np.sin(2*np.pi*n[:,None]/3000 + np.arange(len(self.h)))))
        elif self.config.channel=='hidden_switch':
            changed = n>=4096
            taps[changed] *= np.array([np.exp(1j*.9),-.9,1.3])
        y = np.zeros(len(x),complex)
        for k in range(len(self.h)):
            y += taps[:,k] * combined[len(self.h)-1-k:len(self.h)-1-k+len(x)]
        y += complex(*self.config.offset)
        if self.noise_power:
            noise = self.rng.normal(size=len(x))+1j*self.rng.normal(size=len(x))
            y += np.sqrt(self.noise_power/2)*noise
        self.previous = combined[-(len(self.h)-1):].copy() if len(self.h)>1 else np.empty(0,complex)
        self.clock += len(x)
        return y
