"""Métricas para consultar simulaciones guardadas, incluidas las series antiguas."""
import csv
import json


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
    return totals
