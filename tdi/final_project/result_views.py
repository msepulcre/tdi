"""Métricas para consultar simulaciones guardadas, incluidas las series antiguas."""
import csv
import json
from .config import LinkConfig
from .modulation import constellation


def case_requirement_checks(channel, runs):
    """Compara los resultados por semilla con los requisitos de cada caso."""
    case = channel.rsplit('_',1)[-1]
    if not channel.startswith(('reference_case_','hidden_case_')) or case not in ('a','b','c'):
        return []
    per, goodput, latency = {'a':(.10,2.20,1.50),'b':(.02,1.20,.90),'c':(.05,1.80,1.625)}[case]
    requirements = [
        ('PER final media','packet_error_rate',per,'≤',100,'%'),
        ('Tasa útil media','goodput_mbps',goodput,'≥',1,'Mbit/s'),
        ('Latencia media por paquete','mean_packet_latency_ms',latency,'≤',1,'ms'),
    ]
    if case=='a':
        requirements.append(('Bits de trama antes de FEC','first_frame_bit_ratio',.85,'≤',100,'%'))
    elif case=='b':
        requirements.append(('PER media al primer intento','first_attempt_packet_error_rate',.07,'≤',100,'%'))
    else:
        requirements.append(('Paquetes fuera del plazo de 2 ms','late_or_lost_packets',0,'≤',1,'paquetes'))
    checks = []
    for label,key,limit,relation,scale,unit in requirements:
        values = [run.get(key) for run in runs]
        observed = None if None in values else (
            sum(values) if key=='late_or_lost_packets' else sum(values)/len(values))
        passed = None if observed is None else (observed>=limit if relation=='≥' else observed<=limit)
        checks.append((label,observed,limit,relation,scale,unit,passed))
    return checks


def physical_metrics(metrics, config):
    """Convierte el reloj del enlace y las tasas normalizadas a unidades físicas."""
    period_ms = config.symbol_period_ns / 1e6
    rate_msymbols = 1000 / config.symbol_period_ns
    _, labels = constellation(config.modulation)
    return {'gross_bitrate_mbps':labels.shape[1]*rate_msymbols,
            'goodput_mbps':metrics['goodput_exact_blocks_bits_per_use']*rate_msymbols,
            'mean_packet_latency_ms':metrics['mean_packet_latency_symbols']*period_ms,
            'transfer_duration_ms':metrics['channel_uses']*period_ms}


def saved_runs(folder, seed):
    """Devuelve las carpetas por semilla, sin salir de la simulación elegida."""
    manifest = folder/'ensayos.csv'
    if not (folder/'evaluacion.json').is_file():
        return {seed:folder}
    with manifest.open(encoding='utf-8-sig',newline='') as stream:
        runs = {int(row['seed']):(folder/row['carpeta']).resolve() for row in csv.DictReader(stream)}
    if not runs or not all(path.is_relative_to(folder.resolve()) for path in runs.values()):
        raise ValueError('Las repeticiones deben estar dentro de la simulación.')
    return runs


def run_metrics(folder):
    """Recupera los numeradores de las tasas sin volver a ejecutar el enlace."""
    metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8'))
    packets = metrics['packets']
    periods = metrics['channel_uses']
    # La tasa guardada usa únicamente bits de paquetes íntegros.
    metrics['useful_bits'] = round(metrics['goodput_exact_blocks_bits_per_use']*periods)
    metrics['incorrect_packets'] = round(metrics['packet_error_rate']*packets)
    first_per = metrics.get('first_attempt_packet_error_rate',metrics['packet_error_rate'])
    metrics['first_attempt_incorrect'] = round(first_per*packets)
    metrics.setdefault('retransmissions',0)
    metrics.setdefault('crc_failed_attempts',metrics['crc_failed_packets'])
    metrics.setdefault('mean_packet_latency_symbols',periods/packets)
    if 'goodput_mbps' not in metrics:
        envelope = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))
        metrics.update(physical_metrics(metrics,LinkConfig.from_saved_dict(envelope)))
    if 'first_frame_bit_ratio' not in metrics and 'net_source_ratio' in metrics:
        metrics['first_frame_bit_ratio'] = metrics['net_source_ratio']
    if 'late_or_lost_packets' not in metrics and (folder/'paquetes.csv').is_file():
        period_ms = metrics['transfer_duration_ms']/periods
        with (folder/'paquetes.csv').open(encoding='utf-8-sig',newline='') as stream:
            packets_rows = list(csv.DictReader(stream))
        if packets_rows and {'exact','latency_symbols'} <= packets_rows[0].keys():
            metrics['late_or_lost_packets'] = sum(
                row['exact']!='True' or float(row['latency_symbols'])*period_ms>2.+1e-12
                for row in packets_rows)
    forward = metrics.get('forward_channel_uses',periods)
    metrics['data_symbols'] = forward-metrics['pilot_symbols']-metrics['guard_symbols']
    return metrics


def aggregate_metrics(runs):
    """Suma recuentos y vuelve a dividir por sus denominadores conjuntos."""
    totals = {key:sum(run[key] for run in runs) for key in (
        'errors_before_fec','bits_before_fec','errors_after_fec','bits_after_fec',
        'packets','incorrect_packets','useful_bits','channel_uses','retransmissions','crc_failed_attempts',
    )}
    totals['ber_before_fec'] = totals['errors_before_fec']/totals['bits_before_fec']
    totals['ber_after_fec'] = totals['errors_after_fec']/totals['bits_after_fec']
    totals['packet_error_rate'] = totals['incorrect_packets']/totals['packets']
    totals['goodput_exact_blocks_bits_per_use'] = totals['useful_bits']/totals['channel_uses']
    totals['mean_packet_latency_symbols'] = sum(
        run['mean_packet_latency_symbols']*run['packets'] for run in runs)/totals['packets']
    if all('transfer_duration_ms' in run for run in runs):
        totals['transfer_duration_ms'] = sum(run['transfer_duration_ms'] for run in runs)
        totals['gross_bitrate_mbps'] = runs[0]['gross_bitrate_mbps']
        totals['goodput_mbps'] = totals['useful_bits']/(1000*totals['transfer_duration_ms'])
        totals['mean_packet_latency_ms'] = sum(
            run['mean_packet_latency_ms']*run['packets'] for run in runs)/totals['packets']
    return totals
