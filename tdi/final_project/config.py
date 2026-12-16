"""Configuración serializable: los complejos se representan como pares [I,Q]."""
from dataclasses import dataclass, asdict, fields
import math


@dataclass(frozen=True)
class LinkConfig:
    compression: str = 'none'
    source_block_bytes: int = 128
    lz_window: int = 255
    coding: str = 'hamming'
    parity_bits: int = 3
    generators: tuple = ('1011011','1111001')
    decision_depth: int = 35
    modulation: str = 'QPSK'
    esn0_db: float = 14.0
    noise_enabled: bool = True
    channel: str = 'known_multipath'
    taps: tuple = ((1.,0.),(.35,.15))
    offset: tuple = (0.,0.)
    channel_memory: int = 3
    equalizer: str = 'ls'
    equalizer_length: int = 7
    delay: int = 0
    pilot_symbols: int = 128
    pilot_interval: int = 256
    step: float = .15
    seed: int = 20261211
    delivery_mode: str = 'visualize'
    max_retransmissions: int = 2
    feedback_symbols: int = 16
    turnaround_symbols: int = 32
    decoder_decision: str = 'hard'
    calibration_symbols: int = 32
    interleaver_rows: int = 1
    symbol_period_ns: float = 250.
    doppler_hz: float = 70.
    channel_estimator: str = 'ls'
    estimation_regularization: float = .1
    rs_parity_bytes: int = 16
    kalman_process_ratio: float = .00001
    decision_directed: bool = False
    dfe_feedback_length: int = 3
    legacy_case_model: bool = False

    def validate(self):
        for field in ('noise_enabled', 'decision_directed', 'legacy_case_model'):
            if type(getattr(self, field)) is not bool:
                raise ValueError(f'{field} debe ser booleano')
        enums = {'compression':('none','huffman','arithmetic','lz77'),
                 'coding':('none','hamming','reed_solomon','convolutional','secded'),
                 'modulation':('BPSK','QPSK','16-QAM'),
                 'channel':('known_flat','known_multipath','hidden_fixed','hidden_slow','hidden_switch',
                            'profile_epa','profile_eva','profile_eva_mobile','hidden_profile',
                            'reference_case_a','reference_case_b','reference_case_c',
                            'hidden_case_a','hidden_case_b','hidden_case_c'),
                 'equalizer':('direct','ls','lms','nlms','dfe','zf','estimated_mmse','wiener_oracle'),
                 'channel_estimator':('ls','ridge','kalman'),
                 'delivery_mode':('visualize','reliable'),'decoder_decision':('hard','soft')}
        for key, choices in enums.items():
            if getattr(self,key) not in choices:
                raise ValueError(f'{key}: valor no admitido')
        bounds = {'source_block_bytes':(8,1024),'lz_window':(1,65535),'parity_bits':(2,8),
                  'decision_depth':(1,128),'channel_memory':(1,16),'equalizer_length':(1,64),
                  'pilot_symbols':(8,4096),'pilot_interval':(8,65536),'seed':(0,2**32-1),
                  'max_retransmissions':(0,10),'feedback_symbols':(1,4096),
                  'turnaround_symbols':(0,4096),'calibration_symbols':(8,512),
                  'interleaver_rows':(1,64),'rs_parity_bytes':(2,64),'dfe_feedback_length':(1,16)}
        for key,(low,high) in bounds.items():
            value = getattr(self,key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{key} debe ser entero entre {low} y {high}')
        if type(self.delay) is not int or not 0 <= self.delay < self.equalizer_length:
            raise ValueError('Retardo fuera del ecualizador')
        if self.equalizer!='dfe' and self.pilot_symbols <= self.equalizer_length + self.channel_memory + 2:
            raise ValueError('Se necesitan más pilotos que coeficientes y memoria')
        if not math.isfinite(self.esn0_db) or not -20 <= self.esn0_db <= 80:
            raise ValueError('Es/N0 debe estar entre -20 y 80 dB')
        if not math.isfinite(self.step) or not 0 < self.step < 2:
            raise ValueError('Paso fuera de (0,2)')
        if not math.isfinite(self.symbol_period_ns) or not 200 <= self.symbol_period_ns <= 2000:
            raise ValueError('El periodo de símbolo debe estar entre 200 y 2000 ns')
        if not math.isfinite(self.doppler_hz) or not 0 <= self.doppler_hz <= 1000:
            raise ValueError('Doppler fuera de [0,1000] Hz')
        if not math.isfinite(self.estimation_regularization) or not 0<=self.estimation_regularization<=10000:
            raise ValueError('Regularización de estimación fuera de [0,10000]')
        if not math.isfinite(self.kalman_process_ratio) or not 0 <= self.kalman_process_ratio <= 1:
            raise ValueError('La relación de varianzas de Kalman debe estar entre 0 y 1')
        if self.decision_directed and (self.equalizer not in ('lms','nlms') or self.decoder_decision != 'hard'):
            raise ValueError('El seguimiento dirigido requiere LMS o NLMS y decisión dura')
        if self.equalizer=='dfe':
            if self.decoder_decision!='hard':
                raise ValueError('El DFE requiere decisión dura')
            m, q = self.equalizer_length, self.dfe_feedback_length
            available = self.pilot_symbols - max(m-1, self.delay+q)
            if available <= m+q+1:
                raise ValueError('Aumenta los pilotos o reduce la longitud de los filtros del DFE')
        if self.decoder_decision=='soft':
            if self.coding!='convolutional':
                raise ValueError('La decisión blanda requiere código convolucional')
            m = self.equalizer_length
            available = self.pilot_symbols-self.calibration_symbols-(m-1)-max(m-1,self.delay,self.channel_memory-1)
            if available <= max(m,self.channel_memory+1)+2:
                raise ValueError('Faltan pilotos independientes para ajustar y calibrar la decisión blanda')
        if len(self.generators) != 2 or not all(isinstance(g,str) and 2 <= len(g) <= 10
               and g[0]=='1' and not set(g)-{'0','1'} for g in self.generators) or len(self.generators[0]) != len(self.generators[1]):
            raise ValueError('Generadores convolucionales inválidos')
        if not self.taps or len(self.taps)>16 or any(len(p)!=2 or not all(math.isfinite(v) for v in p) for p in self.taps):
            raise ValueError('taps debe contener de 1 a 16 pares [I,Q] finitos')
        if sum(a*a+b*b for a,b in self.taps) == 0:
            raise ValueError('El canal no puede ser nulo')
        if len(self.offset)!=2 or not all(math.isfinite(v) for v in self.offset):
            raise ValueError('offset debe ser un par [I,Q] finito')
        if self.equalizer == 'wiener_oracle' and (self.channel.startswith('hidden') or self.channel=='profile_eva_mobile'):
            raise ValueError('Wiener ideal sólo está disponible en Plano, Multitrayecto y los perfiles EPA/EVA fijos')
        return self

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        unknown = set(data)-{f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f'Campos de configuración desconocidos: {sorted(unknown)}')
        clean = dict(data)
        for key in ('generators','offset'):
            if key in clean:
                clean[key] = tuple(clean[key])
        if 'taps' in clean:
            clean['taps'] = tuple(tuple(p) for p in clean['taps'])
        return cls(**clean).validate()

    @classmethod
    def from_saved_dict(cls, envelope):
        schema = envelope.get('schema')
        if schema not in (1,2,3,4,5):
            raise ValueError('Versión de experimento no admitida')
        settings = dict(envelope['config'])
        if schema < 4 and settings.get('channel')=='hidden_case_b':
            # El canal móvil de B usaba 500 ns, con independencia del valor guardado.
            settings['symbol_period_ns'] = 500.
        if schema < 5 and settings.get('channel') in ('hidden_case_b','hidden_case_c'):
            settings['legacy_case_model'] = True
        return cls.from_dict(settings)
