"""Canales equivalentes de banda base. Estado y reloj persisten entre llamadas.

Los escenarios ocultos son ocultos por convenio docente; este archivo local
no constituye protección frente a la inspección de su implementación.
"""
import numpy as np
from .profiles import make_profile,SOURCE_URL


class FIRChannel:
    def __init__(self, config):
        self.config = config
        rng = np.random.default_rng(np.random.SeedSequence([config.seed,931]))
        self.profile = None
        self.paths = None
        if config.channel.startswith('profile_') or config.channel=='hidden_profile':
            self.profile = 'EPA' if config.channel=='profile_epa' else 'EVA'
            self.h,self.path_indices,self.amplitudes,self.paths = make_profile(self.profile,config.symbol_period_ns,rng)
            self.frequencies = config.doppler_hz*rng.uniform(-1,1,len(self.amplitudes))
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
        self.noise_power = 10**(-config.esn0_db/10) if config.noise_enabled else 0.

    def public_metadata(self):
        if self.config.channel.startswith('hidden'):
            return {'visibility':'hidden','note':'Modelo oculto por convenio; caracterizar con pilotos.'}
        if self.profile:
            return {'visibility':'profile','profile':self.profile,'source':SOURCE_URL,
                    'symbol_period_ns':self.config.symbol_period_ns,'paths':self.paths,
                    'approximation':'Retardos redondeados; fases aleatorias fijas o Doppler por trayecto, sin espectro clásico completo.'}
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
        if self.config.channel=='profile_eva_mobile':
            taps[:] = 0
            seconds = n*self.config.symbol_period_ns*1e-9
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
