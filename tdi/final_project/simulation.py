"""Motor del enlace: visualización de errores o entrega mediante ARQ limitado."""
from dataclasses import dataclass, field
from time import perf_counter
import numpy as np
from tdi.channel_coding import (hamming_parameters,hamming_encode,hamming_decode,
                               convolutional_encode,convolutional_decode)
from .config import LinkConfig
from .sources import Source
from .frames import encode_frame,decode_frame,bytes_to_bits,bits_to_bytes
from .modulation import modulate,demodulate
from .channel import FIRChannel,effective_esn0_db
from .receiver import receive_chunk
from .result_views import physical_metrics
from .modulation import bit_llr,interleaver_permutation
from tdi.channel_coding.secded import secded_encode,secded_decode
from tdi.channel_coding.convolutional import convolutional_decode_llr
from tdi.channel_coding import reed_solomon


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
    attempts: list = field(default_factory=list)
    channel_metadata: dict = field(default_factory=dict)


def encode_channel(bits, config):
    if config.coding=='none':
        return bits,0
    if config.coding=='reed_solomon':
        return bytes_to_bits(reed_solomon.encode(bits_to_bytes(bits),config.rs_parity_bytes)),0
    if config.coding in ('hamming','secded'):
        _,k,_ = hamming_parameters(config.parity_bits)
        padding = (-len(bits))%k
        encoder = hamming_encode if config.coding=='hamming' else secded_encode
        return encoder(np.pad(bits,(0,padding)),config.parity_bits),padding
    # D-1 ceros adicionales garantizan N bits de salida bajo el contrato
    # retardado de la práctica; además vacían el registro si D>=L.
    padding = max(config.decision_depth-1,len(config.generators[0])-1)
    return convolutional_encode(np.pad(bits,(0,padding)),config.generators),padding


def decode_channel(bits, length, config):
    if config.coding=='none':
        return bits[:length]
    if config.coding=='hamming':
        return hamming_decode(bits,config.parity_bits)[:length]
    if config.coding=='secded':
        return secded_decode(bits,config.parity_bits)[0][:length]
    if config.coding=='reed_solomon':
        return bytes_to_bits(reed_solomon.decode(bits_to_bytes(bits),config.rs_parity_bytes)[0])[:length]
    if config.decoder_decision=='soft':
        return convolutional_decode_llr(bits,config.generators,config.decision_depth)[:length]
    return convolutional_decode(bits,config.generators,config.decision_depth)[:length]


def _receive_attempt(symbols, config, channel, pilots_rng, receiver_state,
                     packet, attempt, chunk_offset, sample_budget):
    """Transmite una copia completa con pilotos nuevos, sin combinar intentos."""
    hard_parts,chunks,scatter,pilot_errors = [],[],[],[]
    for start in range(0,len(symbols),config.pilot_interval):
        symbols_chunk = symbols[start:start+config.pilot_interval]
        weights, kalman = receiver_state
        if config.channel_estimator == 'kalman':
            measured = receive_chunk(channel,symbols_chunk,config,pilots_rng,weights,kalman_state=kalman)
        else:
            measured = receive_chunk(channel,symbols_chunk,config,pilots_rng,weights)
        receiver_state = measured['weights'], measured.get('kalman_state')
        z = measured['equalized']
        if config.decoder_decision=='soft':
            hard_parts.append(bit_llr(z,config.modulation,measured['effective_noise_power'],
                                     measured['effective_gain'],measured['effective_offset']))
        else:
            hard_parts.append(demodulate(z,config.modulation))
        err = measured['pilot_errors']
        pilot_errors.extend(abs(err)**2)
        take = min(len(z),sample_budget)
        if take:
            scatter.append(np.column_stack([symbols_chunk[:take],measured['received'][:take],z[:take]]))
            sample_budget -= take
        estimated_taps = measured['estimated_taps']
        estimated_offset = measured['estimated_offset']
        row = {'packet':packet,'attempt':attempt,'chunk':chunk_offset+len(chunks),
               'clock_end':measured['clock_end'],'data_symbols':len(symbols_chunk),
               'pilot_symbols':measured['pilots'],'guard_symbols':measured['guards'],
               'channel_uses':measured['uses'],
               'pilot_mse_training':float(np.nanmean(abs(err)**2)) if np.any(np.isfinite(err)) else None,
               'diverged':measured['diverged'],
               'calibration_failed':measured.get('calibration_failed',False),
               'calibration_symbols':measured.get('calibration_symbols',0),
               'effective_noise_power':measured.get('effective_noise_power',0.),
               'model_residual_power':measured.get('model_residual_power',0.),
               'effective_gain_i':float(measured.get('effective_gain',1.).real),
               'effective_gain_q':float(complex(measured.get('effective_gain',1.)).imag),
               'channel_estimation_failed':estimated_taps is None,
               'estimated_offset_i':None if estimated_offset is None else float(estimated_offset.real),
               'estimated_offset_q':None if estimated_offset is None else float(estimated_offset.imag)}
        for tap in range(config.channel_memory):
            value = None if estimated_taps is None else estimated_taps[tap]
            row[f'estimated_h{tap}_i'] = None if value is None else float(value.real)
            row[f'estimated_h{tap}_q'] = None if value is None else float(value.imag)
        chunks.append(row)
    samples = np.vstack(scatter) if scatter else np.empty((0,3),complex)
    return np.concatenate(hard_parts),chunks,samples,pilot_errors,receiver_state


def simulate(source: Source, config: LinkConfig) -> SimulationResult:
    config.validate()
    started = perf_counter()
    channel = FIRChannel(config)
    pilots_rng = np.random.default_rng(np.random.SeedSequence([config.seed,933]))
    output = bytearray(len(source.data))
    valid = np.zeros(len(source.data),bool)
    packets,attempts,chunks,scatter,pilot_curves = [],[],[],[],[]
    receiver_state = (None,None)
    sample_count = 0
    wire_bits_once = 0
    reliable = config.delivery_mode=='reliable'
    limit = 1+config.max_retransmissions if reliable else 1
    for packet,offset in enumerate(range(0,len(source.data),config.source_block_bytes)):
        original = source.data[offset:offset+config.source_block_bytes]
        frame = encode_frame(original,config.compression,config.lz_window)
        information = bytes_to_bits(frame)
        wire_bits_once += len(information)
        coded,code_padding = encode_channel(information,config)
        permutation = interleaver_permutation(len(coded),config.interleaver_rows)
        # La misma copia codificada se retransmite. No se reinician canal,
        # ruido, reloj, pilotos ni ecualizador al volver a intentarlo.
        scrambler_rng = np.random.default_rng(np.random.SeedSequence([config.seed,934,packet]))
        scrambler = scrambler_rng.integers(0,2,len(coded),dtype=np.uint8)
        symbols,mod_padding = modulate(coded[permutation] ^ scrambler,config.modulation)
        packet_attempts = []
        packet_clock_start = channel.clock
        for attempt in range(1,limit+1):
            clock_start = channel.clock
            hard,new_chunks,samples,pilot_errors,receiver_state = _receive_attempt(
                symbols,config,channel,pilots_rng,receiver_state,packet,attempt,len(chunks),10000-sample_count)
            chunks.extend(new_chunks)
            if len(samples):
                scatter.append(samples)
                sample_count += len(samples)
            pilot_curves.extend(pilot_errors)
            observed = hard[:len(coded)]
            decoder_values = np.empty(len(coded),dtype=float if config.decoder_decision=='soft' else np.uint8)
            if config.decoder_decision=='soft':
                decoder_values[permutation] = observed*(1-2*scrambler.astype(float))
                decided = (decoder_values>0).astype(np.uint8)
            else:
                decoder_values[permutation] = observed ^ scrambler
                decided = decoder_values
            detected_uncorrectable = False
            if config.coding=='secded':
                decoded,detected = secded_decode(decoder_values,config.parity_bits)
                decoded = decoded[:len(information)]
                detected_uncorrectable = bool(np.any(detected))
            elif config.coding=='reed_solomon':
                restored_frame,detected_uncorrectable = reed_solomon.decode(
                    bits_to_bytes(decoder_values),config.rs_parity_bytes)
                decoded = bytes_to_bits(restored_frame)
            else:
                decoded = decode_channel(decoder_values,len(information),config)
            eb = int(np.count_nonzero(coded!=decided))
            ea = int(np.count_nonzero(information!=decoded))
            restored,crc_ok = decode_frame(bits_to_bytes(decoded),config.source_block_bytes)
            diverged = any(c['diverged'] for c in new_chunks)
            receiver_failed = any(c['calibration_failed'] for c in new_chunks)
            decodable = restored is not None and len(restored)==len(original) and not diverged and not receiver_failed
            # Esta decisión sólo usa información del receptor. La comparación
            # con el original, más abajo, pertenece exclusivamente al evaluador.
            accepted = decodable and bool(crc_ok) and not detected_uncorrectable
            delivered = accepted if reliable else decodable
            forward_end = channel.clock
            feedback = config.feedback_symbols if reliable else 0
            turnaround = config.turnaround_symbols if reliable else 0
            channel.advance(feedback+turnaround)
            payload_exact = decodable and restored==original
            row = {'packet':packet,'attempt':attempt,'source_bytes':len(original),
                   'wire_bits':len(information),'coded_bits':len(coded),
                   'code_padding_bits':code_padding,'modulation_padding_bits':mod_padding,
                   'errors_before_fec':eb,'errors_after_fec':ea,
                   'forward_channel_uses':forward_end-clock_start,
                   'feedback_channel_uses':feedback,'turnaround_channel_uses':turnaround,
                   'channel_uses':channel.clock-clock_start,
                   'clock_start':clock_start,'clock_forward_end':forward_end,'clock_end':channel.clock,
                   'crc_ok':bool(crc_ok),'decodable':bool(decodable),
                   'receiver_accepted':bool(accepted),'delivered':bool(delivered),
                   'payload_exact':bool(payload_exact),'exact':bool(delivered and payload_exact),
                   'feedback':('ACK' if accepted else 'NACK') if reliable else 'none',
                   'fec_detected_uncorrectable':detected_uncorrectable,
                   'diverged':bool(diverged)}
            attempts.append(row)
            packet_attempts.append(row)
            if delivered:
                output[offset:offset+len(original)] = restored
                valid[offset:offset+len(original)] = True
            if not reliable or accepted:
                break
        final = packet_attempts[-1]
        summed_fields = ('wire_bits','coded_bits','code_padding_bits','modulation_padding_bits',
                         'errors_before_fec','errors_after_fec','forward_channel_uses',
                         'feedback_channel_uses','turnaround_channel_uses','channel_uses')
        summary = {key:sum(a[key] for a in packet_attempts) for key in summed_fields}
        summary.update({'packet':packet,'source_offset':offset,'source_bytes':len(original),
                        'attempts':len(packet_attempts),'retransmissions':len(packet_attempts)-1,
                        'clock_start':packet_clock_start,'clock_end':channel.clock,
                        'latency_symbols':channel.clock-packet_clock_start,
                        'first_attempt_exact':packet_attempts[0]['exact'],
                        'crc_ok':final['crc_ok'],'decodable':final['decodable'],
                        'receiver_accepted':final['receiver_accepted'],'delivered':final['delivered'],
                        'exact':final['exact'],'exhausted':bool(reliable and not final['receiver_accepted']),
                        'diverged':any(a['diverged'] for a in packet_attempts)})
        packets.append(summary)
    reference = np.frombuffer(source.data,dtype=np.uint8)
    reconstructed = np.frombuffer(bytes(output),dtype=np.uint8)
    known_errors = np.unpackbits(reference[valid]^reconstructed[valid]).sum() if np.any(valid) else 0
    exact_bytes = (reference==reconstructed)&valid
    exact_packets = sum(row['exact'] for row in packets)
    errors_before = sum(a['errors_before_fec'] for a in attempts)
    errors_after = sum(a['errors_after_fec'] for a in attempts)
    bits_before = sum(a['coded_bits'] for a in attempts)
    bits_after = sum(a['wire_bits'] for a in attempts)
    uses = channel.clock
    metrics = {'source_bytes':len(source.data),'packets':len(packets),'delivery_mode':config.delivery_mode,
               'transmission_attempts':len(attempts),'retransmissions':len(attempts)-len(packets),
               'ack_messages':sum(a['feedback']=='ACK' for a in attempts),
               'nack_messages':sum(a['feedback']=='NACK' for a in attempts),
               'accepted_packets':sum(p['receiver_accepted'] for p in packets),
               'delivered_packets':sum(p['delivered'] for p in packets),
               'exhausted_packets':sum(p['exhausted'] for p in packets),
               'accepted_corrupt_packets':sum(p['receiver_accepted'] and not p['exact'] for p in packets),
               'errors_before_fec':errors_before,'bits_before_fec':bits_before,
               'ber_before_fec':errors_before/bits_before,
               'errors_after_fec':errors_after,'bits_after_fec':bits_after,
               'ber_after_fec':errors_after/bits_after,
               'first_attempt_packet_error_rate':1-sum(p['first_attempt_exact'] for p in packets)/len(packets),
               'packet_error_rate':1-exact_packets/len(packets),
               'attempt_payload_error_rate':1-sum(a['payload_exact'] for a in attempts)/len(attempts),
               'undecodable_packets':sum(not p['decodable'] for p in packets),
               'crc_failed_packets':sum(not p['crc_ok'] for p in packets),
               'crc_failed_attempts':sum(not a['crc_ok'] for a in attempts),
               'diverged_chunks':sum(c['diverged'] for c in chunks),
               'calibration_failed_chunks':sum(c['calibration_failed'] for c in chunks),
               'fec_detected_uncorrectable_attempts':sum(a['fec_detected_uncorrectable'] for a in attempts),
               'exact_reconstruction':bool(np.all(exact_bytes)),
               'valid_bytes':int(valid.sum()),'exact_bytes':int(exact_bytes.sum()),
               'byte_error_or_erasure_rate':float(1-exact_bytes.mean()),
               'source_ber_on_decodable_blocks':float(known_errors/(8*valid.sum())) if np.any(valid) else None,
               'channel_uses':uses,'forward_channel_uses':sum(a['forward_channel_uses'] for a in attempts),
               'feedback_channel_uses':sum(a['feedback_channel_uses'] for a in attempts),
               'turnaround_channel_uses':sum(a['turnaround_channel_uses'] for a in attempts),
               'pilot_symbols':sum(c['pilot_symbols'] for c in chunks),
               'guard_symbols':sum(c['guard_symbols'] for c in chunks),
               'wire_bits_first_transmission':wire_bits_once,
               'wire_bits_including_metadata':bits_after,
               'net_source_ratio':wire_bits_once/(8*len(source.data)),
               'mean_packet_latency_symbols':float(np.mean([p['latency_symbols'] for p in packets])),
               'max_packet_latency_symbols':max(p['latency_symbols'] for p in packets),
               'mean_attempts_per_packet':len(attempts)/len(packets),
               'goodput_exact_blocks_bits_per_use':8*sum(p['source_bytes'] for p in packets if p['exact'])/uses,
               'image_mse_on_decodable_pixels':float(np.mean((reference[valid].astype(float)-reconstructed[valid])**2))
                    if source.kind=='image' and np.any(valid) else None,
               'seconds':perf_counter()-started}
    metrics.update(physical_metrics(metrics,config),effective_esn0_db=float(effective_esn0_db(config)),
                   first_frame_bit_ratio=wire_bits_once/(8*len(source.data)),
                   late_or_lost_packets=sum(not packet['exact'] or
                       packet['latency_symbols']*config.symbol_period_ns>2e6+1e-6 for packet in packets))
    # Nombres nuevos precisan el denominador en ARQ. Se conservan los nombres
    # históricos para no romper los análisis CSV de la primera versión.
    metrics['source_ber_on_delivered_blocks'] = metrics['source_ber_on_decodable_blocks']
    if source.kind=='image':
        image_valid = valid.reshape(source.shape)
        pixel_valid = image_valid.all(axis=-1) if image_valid.ndim==3 else image_valid
        delta = reference.reshape(source.shape).astype(float)-reconstructed.reshape(source.shape)
        image_mse = float(np.mean(delta[pixel_valid]**2)) if np.any(pixel_valid) else None
        metrics['image_mse_on_decodable_pixels'] = image_mse
        metrics['image_mse_on_delivered_pixels'] = image_mse
        metrics['delivered_pixels'] = int(pixel_valid.sum())
        metrics['image_pixels'] = int(pixel_valid.size)
    else:
        metrics['image_mse_on_delivered_pixels'] = None
        metrics['delivered_pixels'] = None
        metrics['image_pixels'] = None
    return SimulationResult(config,source,bytes(output),valid,metrics,packets,chunks,
                            np.vstack(scatter) if scatter else np.empty((0,3)),np.asarray(pilot_curves),attempts,channel.public_metadata())
