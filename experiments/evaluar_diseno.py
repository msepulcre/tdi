"""Evalúa una configuración guardada con varias semillas y objetivos explícitos."""
import argparse
import json
from pathlib import Path
from tdi.final_project.reporting import load_experiment
from tdi.final_project.evaluation import evaluate_design,DesignGoals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('experiment',type=Path)
    parser.add_argument('--trials',type=int,default=3)
    parser.add_argument('--packet-error-max',type=float,default=.1)
    parser.add_argument('--goodput-min',type=float,default=.1)
    parser.add_argument('--latency-max',type=float,default=10000.)
    parser.add_argument('--output',type=Path,default=Path('resultados/proyecto_final'))
    args = parser.parse_args()
    source,config = load_experiment(args.experiment)
    goals = DesignGoals(args.packet_error_max,args.goodput_min,args.latency_max)
    report,folder = evaluate_design(source,config,goals,args.trials,args.output)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    print(f'Evaluación guardada en: {folder}')


if __name__=='__main__':
    main()
