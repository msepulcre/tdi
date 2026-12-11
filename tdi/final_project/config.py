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

    def validate(self):
        if type(self.noise_enabled) is not bool:
            raise ValueError('noise_enabled debe ser booleano')
        enums = {'compression':('none','huffman','arithmetic','lz77'),
                 'coding':('none','hamming','convolutional'),
                 'modulation':('BPSK','QPSK','16-QAM'),
                 'channel':('known_flat','known_multipath','hidden_fixed','hidden_slow','hidden_switch'),
                 'equalizer':('direct','ls','lms','nlms','wiener_oracle'),
                 'delivery_mode':('visualize','reliable')}
        for key, choices in enums.items():
            if getattr(self,key) not in choices:
                raise ValueError(f'{key}: valor no admitido')
        bounds = {'source_block_bytes':(8,1024),'lz_window':(1,65535),'parity_bits':(2,8),
                  'decision_depth':(1,128),'channel_memory':(1,16),'equalizer_length':(1,64),
                  'pilot_symbols':(8,4096),'pilot_interval':(8,65536),'seed':(0,2**32-1),
                  'max_retransmissions':(0,10),'feedback_symbols':(1,4096),
                  'turnaround_symbols':(0,4096)}
        for key,(low,high) in bounds.items():
            value = getattr(self,key)
            if type(value) is not int or not low <= value <= high:
                raise ValueError(f'{key} debe ser entero entre {low} y {high}')
        if type(self.delay) is not int or not 0 <= self.delay < self.equalizer_length:
            raise ValueError('Retardo fuera del ecualizador')
        if self.pilot_symbols <= self.equalizer_length + self.channel_memory + 2:
            raise ValueError('Se necesitan más pilotos que coeficientes y memoria')
        if not math.isfinite(self.esn0_db) or not -20 <= self.esn0_db <= 80:
            raise ValueError('Es/N0 debe estar entre -20 y 80 dB')
        if not math.isfinite(self.step) or not 0 < self.step < 2:
            raise ValueError('Paso fuera de (0,2)')
        if len(self.generators) != 2 or not all(isinstance(g,str) and 2 <= len(g) <= 10
               and g[0]=='1' and not set(g)-{'0','1'} for g in self.generators) or len(self.generators[0]) != len(self.generators[1]):
            raise ValueError('Generadores convolucionales inválidos')
        if not self.taps or len(self.taps)>16 or any(len(p)!=2 or not all(math.isfinite(v) for v in p) for p in self.taps):
            raise ValueError('taps debe contener de 1 a 16 pares [I,Q] finitos')
        if sum(a*a+b*b for a,b in self.taps) == 0:
            raise ValueError('El canal no puede ser nulo')
        if len(self.offset)!=2 or not all(math.isfinite(v) for v in self.offset):
            raise ValueError('offset debe ser un par [I,Q] finito')
        if self.equalizer == 'wiener_oracle' and self.channel.startswith('hidden'):
            raise ValueError('El receptor ideal no está disponible en los canales ocultos')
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
