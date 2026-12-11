"""Motor de una transmisión. Sin dependencia del GUI ni escritura de resultados."""
from dataclasses import dataclass
from time import perf_counter
import numpy as np
from tdi.channel_coding import (hamming_parameters,hamming_encode,hamming_decode,
                               convolutional_encode,convolutional_decode)
from .config import LinkConfig
from .sources import Source
from .frames import encode_frame,decode_frame,bytes_to_bits,bits_to_bytes
from .modulation import modulate,demodulate
from .channel import FIRChannel
from .receiver import receive_chunk


@dataclass
class SimulationResult:
    config: LinkConfig
    source: Source
    reconstructed: bytes
    valid_bytes: np.ndarray
    metrics: dict
    packets: list
    chunks: list
    constellation: np.ndarray
    pilot_errors: np.ndarray


def encode_channel(bits, config):
    if config.coding=='none':
        return bits,0
    if config.coding=='hamming':
        _,k,_ = hamming_parameters(config.parity_bits)
        padding = (-len(bits))%k
        return hamming_encode(np.pad(bits,(0,padding)),config.parity_bits),padding
    # D-1 ceros adicionales garantizan N bits de salida bajo el contrato
    # retardado de la práctica; aportan además memoria final nula si D>=L.
    padding = max(config.decision_depth-1,len(config.generators[0])-1)
    return convolutional_encode(np.pad(bits,(0,padding)),config.generators),padding


def decode_channel(bits, length, config):
    if config.coding=='none':
        return bits[:length]
    if config.coding=='hamming':
        return hamming_decode(bits,config.parity_bits)[:length]
    return convolutional_decode(bits,config.generators,config.decision_depth)[:length]


def simulate(source: Source, config: LinkConfig) -> SimulationResult:
    config.validate()
    started = perf_counter()
    channel = FIRChannel(config)
    pilots_rng = np.random.default_rng(np.random.SeedSequence([config.seed,933]))
    output = bytearray(len(source.data))
    valid = np.zeros(len(source.data),bool)
    packets,chunks,scatter,pilot_curves = [],[],[],[]
    errors_before=bits_before=errors_after=bits_after=uses=pilot_count=guards=wire_bits=0
    weights = None
    for packet,offset in enumerate(range(0,len(source.data),config.source_block_bytes)):
        original = source.data[offset:offset+config.source_block_bytes]
        frame = encode_frame(original,config.compression,config.lz_window)
        information = bytes_to_bits(frame)
        coded,code_padding = encode_channel(information,config)
        # Scrambler conocido tras FEC: blanquea el flujo y se invierte antes de
        # decodificar. No aporta información del original al receptor.
        scrambler_rng = np.random.default_rng(np.random.SeedSequence([config.seed,934,packet]))
        scrambler = scrambler_rng.integers(0,2,len(coded),dtype=np.uint8)
        symbols,mod_padding = modulate(coded ^ scrambler,config.modulation)
        hard_parts = []
        packet_uses = 0
        packet_diverged = False
        for start in range(0,len(symbols),config.pilot_interval):
            symbols_chunk = symbols[start:start+config.pilot_interval]
            measured = receive_chunk(channel,symbols_chunk,config,pilots_rng,weights)
            weights = measured['weights']
            z = measured['equalized']
            hard_parts.append(demodulate(z,config.modulation))
            err = measured['pilot_errors']
            pilot_curves.extend(abs(err)**2)
            if sum(len(s) for s in scatter)<10000:
                scatter.append(np.column_stack([symbols_chunk,measured['received'],z]))
            row = {'packet':packet,'chunk':len(chunks),'clock_end':measured['clock_end'],
                   'data_symbols':len(symbols_chunk),'pilot_symbols':measured['pilots'],
                   'guard_symbols':measured['guards'],'channel_uses':measured['uses'],
                   'pilot_mse_training':float(np.nanmean(abs(err)**2)) if np.any(np.isfinite(err)) else None,
                   'diverged':measured['diverged']}
            row['estimated_offset_i'] = float(measured['estimated_offset'].real)
            row['estimated_offset_q'] = float(measured['estimated_offset'].imag)
            for tap,value in enumerate(measured['estimated_taps']):
                row[f'estimated_h{tap}_i'] = float(value.real)
                row[f'estimated_h{tap}_q'] = float(value.imag)
            chunks.append(row)
            packet_diverged |= measured['diverged']
            packet_uses += measured['uses']
            pilot_count += measured['pilots']
            guards += measured['guards']
        decided = np.concatenate(hard_parts)[:len(coded)] ^ scrambler
        decoded = decode_channel(decided,len(information),config)
        eb = int(np.count_nonzero(coded!=decided))
        ea = int(np.count_nonzero(information!=decoded))
        restored,crc_ok = decode_frame(bits_to_bytes(decoded),config.source_block_bytes)
        if restored is not None and len(restored)==len(original) and not packet_diverged:
            output[offset:offset+len(original)] = restored
            valid[offset:offset+len(original)] = True
        else:
            restored = None
        correct = restored == original
        packets.append({'packet':packet,'source_offset':offset,'source_bytes':len(original),
                        'wire_bits':len(information),'coded_bits':len(coded),
                        'code_padding_bits':code_padding,'modulation_padding_bits':mod_padding,
                        'errors_before_fec':eb,'errors_after_fec':ea,
                        'channel_uses':packet_uses,'crc_ok':bool(crc_ok),
                        'decodable':restored is not None,'exact':correct,'diverged':packet_diverged})
        errors_before+=eb; bits_before+=len(coded)
        errors_after+=ea; bits_after+=len(information)
        uses+=packet_uses; wire_bits+=len(information)
    reference = np.frombuffer(source.data,dtype=np.uint8)
    reconstructed = np.frombuffer(bytes(output),dtype=np.uint8)
    known_errors = np.unpackbits(reference[valid]^reconstructed[valid]).sum() if np.any(valid) else 0
    exact_bytes = (reference==reconstructed)&valid
    exact_packets = sum(row['exact'] for row in packets)
    metrics = {'source_bytes':len(source.data),'packets':len(packets),
               'errors_before_fec':errors_before,'bits_before_fec':bits_before,
               'ber_before_fec':errors_before/bits_before,
               'errors_after_fec':errors_after,'bits_after_fec':bits_after,
               'ber_after_fec':errors_after/bits_after,
               'packet_error_rate':1-exact_packets/len(packets),
               'undecodable_packets':sum(not p['decodable'] for p in packets),
               'crc_failed_packets':sum(not p['crc_ok'] for p in packets),
               'diverged_chunks':sum(c['diverged'] for c in chunks),
               'exact_reconstruction':bool(np.all(exact_bytes)),
               'valid_bytes':int(valid.sum()),'exact_bytes':int(exact_bytes.sum()),
               'byte_error_or_erasure_rate':float(1-exact_bytes.mean()),
               'source_ber_on_decodable_blocks':float(known_errors/(8*valid.sum())) if np.any(valid) else None,
               'channel_uses':uses,'pilot_symbols':pilot_count,'guard_symbols':guards,
               'wire_bits_including_metadata':wire_bits,
               'net_source_ratio':wire_bits/(8*len(source.data)),
               'goodput_exact_blocks_bits_per_use':8*sum(p['source_bytes'] for p in packets if p['exact'])/uses,
               'image_mse_on_decodable_pixels':float(np.mean((reference[valid].astype(float)-reconstructed[valid])**2))
                    if source.kind=='image' and np.any(valid) else None,
               'seconds':perf_counter()-started}
    return SimulationResult(config,source,bytes(output),valid,metrics,packets,chunks,
                            np.vstack(scatter)[:10000] if scatter else np.empty((0,3)),np.asarray(pilot_curves))
