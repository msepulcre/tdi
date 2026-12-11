"""Compara visualización y ARQ con 0, 1 y 3 retransmisiones por paquete.

Guarda cada ensayo completo y un resumen CSV/PNG/PDF de varias semillas.
Las medias son descriptivas; no constituyen una garantía de fiabilidad.
"""
import argparse
from dataclasses import replace
from pathlib import Path
import tempfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import Source,demo_text,demo_image
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import save_experiment,write_csv,write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trials',type=int,default=3)
    parser.add_argument('--esn0-db',type=float,default=7.)
    parser.add_argument('--demo',choices=('text','image'),default='text')
    parser.add_argument('--output',type=Path,default=Path('resultados/proyecto_final'))
    args = parser.parse_args()
    if not 1<=args.trials<=20:
        parser.error('--trials debe estar entre 1 y 20')
    base = args.output.resolve()
    comparison_root = base/'comparaciones'
    comparison_root.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='entrega_',dir=comparison_root))
    text = demo_text()
    source = Source(text.data*4,'text',name='Quijote: fragmento repetido 4 veces') if args.demo=='text' else demo_image(32)
    config = LinkConfig(channel='known_flat',taps=((1.,0.),),channel_memory=1,
                        equalizer_length=3,pilot_symbols=64,pilot_interval=512,
                        source_block_bytes=64,esn0_db=args.esn0_db)
    settings = [('Visualizar','visualize',0),('ARQ 0','reliable',0),
                ('ARQ 1','reliable',1),('ARQ 3','reliable',3)]
    rows = []
    for trial in range(args.trials):
        for label,mode,retries in settings:
            cfg = replace(config,seed=config.seed+trial,delivery_mode=mode,max_retransmissions=retries)
            result = simulate(source,cfg)
            saved = save_experiment(result,base,f'comparacion_{label}_{trial+1}')
            m = result.metrics
            row = {'setting':label,'seed':cfg.seed,'packets':m['packets'],
                   'max_retransmissions':retries,'retransmissions':m['retransmissions'],
                   'first_attempt_packet_error_rate':m['first_attempt_packet_error_rate'],
                   'packet_error_rate':m['packet_error_rate'],
                   'goodput_bits_per_use':m['goodput_exact_blocks_bits_per_use'],
                   'mean_packet_latency_symbols':m['mean_packet_latency_symbols'],
                   'channel_uses':m['channel_uses'],'feedback_channel_uses':m['feedback_channel_uses'],
                   'turnaround_channel_uses':m['turnaround_channel_uses'],
                   'exact_reconstruction':m['exact_reconstruction'],'experiment_folder':saved.name}
            rows.append(row)
            print(f"{label}, semilla {cfg.seed}: error final {m['packet_error_rate']:.3f}; "
                  f"goodput {m['goodput_exact_blocks_bits_per_use']:.3f}",flush=True)
    write_csv(folder/'ensayos.csv',rows)
    means = []
    measured = ('packet_error_rate','goodput_bits_per_use','mean_packet_latency_symbols',
                'retransmissions','channel_uses')
    for label,_,_ in settings:
        selected = [r for r in rows if r['setting']==label]
        means.append({'setting':label,'trials':len(selected),
                      **{key:float(np.mean([r[key] for r in selected])) for key in measured}})
    write_csv(folder/'medias.csv',means)
    write_json(folder/'comparacion.json',{'schema':1,'esn0_db':args.esn0_db,
               'source':source.metadata(),'baseline_config':config.to_dict(),'trials':args.trials,
               'means':means,'note':'Medias descriptivas; las retransmisiones cambian el consumo temporal y de ruido.'})
    fig,axes = plt.subplots(1,3,figsize=(12,3.8),layout='constrained')
    for ax,key,title in zip(axes,('packet_error_rate','goodput_bits_per_use','mean_packet_latency_symbols'),
                           ('Fracción final de paquetes incorrectos','Bits útiles / uso total','Latencia media (símbolos)')):
        for x,(label,_,_) in enumerate(settings):
            values = [r[key] for r in rows if r['setting']==label]
            ax.scatter([x]*len(values),values,alpha=.5,s=18)
        ax.plot(range(len(means)),[r[key] for r in means],'o-',label='Media')
        ax.set_xticks(range(len(means)),[r['setting'] for r in means],rotation=25)
        ax.set_title(title,fontsize=9)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=.25)
    axes[0].set_ylim(0,1)
    axes[0].legend(fontsize=8)
    fig.savefig(folder/'comparacion.png',dpi=180)
    fig.savefig(folder/'comparacion.pdf')
    plt.close(fig)
    print(f'Resumen guardado en: {folder}')


if __name__=='__main__':
    main()
