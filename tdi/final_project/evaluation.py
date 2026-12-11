"""Evaluación de objetivos observados sobre ejecuciones con semillas distintas."""
from dataclasses import dataclass,asdict,replace
from pathlib import Path
import tempfile
import numpy as np
from .simulation import simulate
from .reporting import save_experiment,write_csv,write_json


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


def evaluate_design(source,config,goals,trials=3,base='resultados/proyecto_final',progress=None):
    goals.validate()
    config.validate()
    if type(trials) is not int or not 3<=trials<=20 or config.seed+trials-1>2**32-1:
        raise ValueError('Usar entre 3 y 20 semillas consecutivas válidas')
    base = Path(base).resolve()
    folder_root = base/'evaluaciones'
    folder_root.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='evaluacion_',dir=folder_root))
    rows = []
    for i in range(trials):
        cfg = replace(config,seed=config.seed+i)
        result = simulate(source,cfg)
        saved = save_experiment(result,base,f'evaluacion_{folder.name}_{i+1}')
        m = result.metrics
        rows.append({'seed':cfg.seed,'packets':m['packets'],'packet_error_rate':m['packet_error_rate'],
                     'goodput_bits_per_use':m['goodput_exact_blocks_bits_per_use'],
                     'latency_symbols':m['mean_packet_latency_symbols'],
                     'exact_reconstruction':m['exact_reconstruction'],'experiment_folder':saved.name})
        if progress:
            progress(i+1,trials)
    summary = {}
    for key in ('packet_error_rate','goodput_bits_per_use','latency_symbols'):
        values = np.array([r[key] for r in rows])
        summary[key] = {'mean':float(values.mean()),'std_between_runs':float(values.std(ddof=1)),
                        'min':float(values.min()),'max':float(values.max())}
    checks = {'packet_error':summary['packet_error_rate']['mean']<=goals.packet_error_max,
              'goodput':summary['goodput_bits_per_use']['mean']>=goals.goodput_min,
              'latency':summary['latency_symbols']['mean']<=goals.latency_max_symbols}
    report = {'schema':1,'trials':trials,'goals':asdict(goals),'config':config.to_dict(),
              'source':source.metadata(),'summary':summary,'checks':checks,'all_met_in_sample':all(checks.values()),
              'note':'Objetivos comparados con medias observadas; no certifican probabilidades ni rendimiento fuera de la muestra.'}
    write_csv(folder/'ensayos.csv',rows)
    write_json(folder/'evaluacion.json',report)
    return report,folder
