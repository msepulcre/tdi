"""Evaluación de objetivos observados sobre ejecuciones con semillas distintas."""
from dataclasses import dataclass,asdict,replace
from pathlib import Path
import tempfile
import numpy as np
from .simulation import simulate
from .reporting import save_experiment,write_csv,write_json
from .result_views import physical_metrics


@dataclass(frozen=True)
class DesignGoals:
    packet_error_max: float = .1
    goodput_min: float = .1
    latency_max_symbols: float = 10000.

    def validate(self):
        if not 0<=self.packet_error_max<=1 or self.goodput_min<0 or self.latency_max_symbols<=0:
            raise ValueError('Objetivos fuera de rango')
        if not all(np.isfinite(v) for v in asdict(self).values()):
            raise ValueError('Los objetivos deben ser finitos')
        return self


def _evaluate(source,config,goals,trials,collect,progress):
    if goals is not None:
        goals.validate()
    config.validate()
    minimum = 2 if goals is None else 3
    if type(trials) is not int or not minimum<=trials<=20 or config.seed+trials-1>2**32-1:
        raise ValueError(f'Usar entre {minimum} y 20 semillas consecutivas válidas')
    rows = []
    for i in range(trials):
        cfg = replace(config,seed=config.seed+i)
        result = simulate(source,cfg)
        m = result.metrics
        rows.append({'seed':cfg.seed,'packets':m['packets'],'packet_error_rate':m['packet_error_rate'],
                     'goodput_bits_per_use':m['goodput_exact_blocks_bits_per_use'],
                     'latency_symbols':m['mean_packet_latency_symbols'],
                     'exact_reconstruction':m['exact_reconstruction']})
        rows[-1].update(physical_metrics(m,cfg))
        rows[-1].update(collect(result, i))
        if progress:
            progress(i+1,trials)
    summary = {}
    for key in ('packet_error_rate','goodput_bits_per_use','latency_symbols','gross_bitrate_mbps',
                'goodput_mbps','mean_packet_latency_ms','transfer_duration_ms'):
        values = np.array([r[key] for r in rows])
        summary[key] = {'mean':float(values.mean()),'std_between_runs':float(values.std(ddof=1)),
                        'min':float(values.min()),'max':float(values.max())}
    report = {'schema':1,'trials':trials,'config':config.to_dict(),
              'source':source.metadata(),'summary':summary}
    if goals is not None:
        checks = {'packet_error':summary['packet_error_rate']['mean']<=goals.packet_error_max,
                  'goodput':summary['goodput_bits_per_use']['mean']>=goals.goodput_min,
                  'latency':summary['latency_symbols']['mean']<=goals.latency_max_symbols}
        report.update(goals=asdict(goals), checks=checks, all_met_in_sample=all(checks.values()),
                      note='Objetivos comparados con medias observadas; no certifican probabilidades ni rendimiento fuera de la muestra.')
    return report, rows


def simulate_series(source, config, goals, trials, progress=None):
    """Repite la configuración y devuelve los resultados sin escribir en disco."""
    results = []
    def collect(result, _index):
        results.append(result)
        return {}
    report, rows = _evaluate(source,config,goals,trials,collect,progress)
    return report, rows, results


def evaluate_design(source,config,goals,trials=3,base='resultados/proyecto_final',progress=None):
    """Conserva las salidas por semilla de la herramienta de línea de comandos."""
    base = Path(base).resolve()
    folder_root = base/'evaluaciones'
    folder_root.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='evaluacion_',dir=folder_root))
    def collect(result, index):
        saved = save_experiment(result,base,f'evaluacion_{folder.name}_{index+1}')
        return {'experiment_folder':saved.name}
    report, rows = _evaluate(source,config,goals,trials,collect,progress)
    write_csv(folder/'ensayos.csv',rows)
    write_json(folder/'evaluacion.json',report)
    return report,folder
