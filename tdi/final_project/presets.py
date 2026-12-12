"""Puntos de partida para investigar; no son soluciones óptimas garantizadas."""
from dataclasses import replace
from .config import LinkConfig


def presets():
    base = LinkConfig()
    return {
        'Base QPSK':base,
        'Texto · LZ77 y convolucional':replace(base,compression='lz77',coding='convolutional',
                decoder_decision='soft',interleaver_rows=8,pilot_symbols=160),
        'Imagen · Reed–Solomon':replace(base,coding='reed_solomon',interleaver_rows=8),
        'EPA · perfil publicado':replace(base,channel='profile_epa',channel_memory=3,
                equalizer_length=11,delay=3,pilot_symbols=192),
        'EVA · multitrayecto extendido':replace(base,channel='profile_eva',channel_memory=12,
                equalizer_length=25,delay=12,pilot_symbols=256,coding='convolutional',
                decoder_decision='soft',interleaver_rows=8),
        'Oculto · caracterización':replace(base,channel='hidden_fixed',equalizer='ls',
                equalizer_length=11,delay=3,pilot_symbols=192),
        'Entrega fiable':replace(base,delivery_mode='reliable',max_retransmissions=3)}
