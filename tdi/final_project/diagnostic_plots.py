"""Figuras de diagnóstico guardadas con cada simulación y mostradas en el panel."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter, ScalarFormatter
import numpy as np


RUN_PLOTS = ('amplitud', 'ber_etapas', 'per_intentos')
SERIES_PLOTS = ('ber_semillas', 'per_semillas', 'coste_semillas')


def _missing(folder, stem):
    return [extension for extension in ('png','pdf') if not (folder/f'{stem}.{extension}').is_file()]


def _save(folder, stem, draw):
    extensions = _missing(folder,stem)
    if not extensions:
        return
    fig = Figure(figsize=(5,3.8),layout='constrained')
    ax = fig.subplots()
    ax.set_axisbelow(True)
    ax.grid(axis='y',alpha=.25)
    draw(ax)
    for extension in extensions:
        with NamedTemporaryFile(dir=folder,prefix='.figura_',delete=False) as stream:
            temporary = Path(stream.name)
        try:
            fig.savefig(temporary,format=extension,dpi=180)
            temporary.replace(folder/f'{stem}.{extension}')
        finally:
            temporary.unlink(missing_ok=True)


def _seed_axis(ax, runs):
    seeds = list(runs)
    ax.set_xticks(np.arange(len(seeds)),seeds,rotation=55 if len(seeds)>5 else 0,
                  fontsize=7 if len(seeds)>10 else 9)
    ax.set_xlabel('Semilla')


def _rate_plot(ax, runs, first, second, labels, ylabel, combined=None):
    series = len(runs)>1
    if series:
        positions = np.arange(len(runs))
        for offset,values,label in zip((-.13,.13),(first,second),labels):
            ax.plot(positions+offset,values,'o',markersize=4,label=label)
        _seed_axis(ax,runs)
        if combined is not None:
            ax.axhline(combined,color='.35',linestyle='--',linewidth=1,label='BER conjunta')
        ax.legend(loc='upper right',fontsize=8)
    else:
        heights = (first[0],second[0])
        ax.bar(labels,heights,color=('C0','C1'),width=.5)
        ax.plot([0,1],heights,'_',color='.25',markersize=12)
    if ylabel=='PER':
        ax.set_ylim(-.03,1.05)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    else:
        maximum = max(.001,*first,*second)
        ax.set_ylim(-.05*maximum,1.2*maximum)
        formatter = ScalarFormatter(useMathText=True)
        formatter.set_powerlimits((-3,3))
        ax.yaxis.set_major_formatter(formatter)
    ax.set_ylabel(ylabel)


def _draw_ber(ax, runs, combined=None):
    first = [m['ber_before_fec'] for m in runs.values()]
    second = [m['ber_after_fec'] for m in runs.values()]
    _rate_plot(ax,runs,first,second,('Antes de FEC','Después de FEC'),'BER',combined)


def _draw_per(ax, runs):
    first = [m['first_attempt_incorrect']/m['packets'] for m in runs.values()]
    second = [m['packet_error_rate'] for m in runs.values()]
    _rate_plot(ax,runs,first,second,('Primer intento','Al finalizar'),'PER')


def _draw_cost(ax, runs):
    positions = np.arange(len(runs))
    bottom = np.zeros(len(runs),dtype=int)
    for label,key in (('Datos','data_symbols'),('Pilotos','pilot_symbols'),('Guardas','guard_symbols'),
                      ('ACK/NACK','feedback_channel_uses'),('Espera','turnaround_channel_uses')):
        values = [metrics.get(key,0) for metrics in runs.values()]
        ax.bar(positions,values,bottom=bottom,label=label)
        bottom += values
    _seed_axis(ax,runs)
    ax.set_ylabel('Períodos de símbolo')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.31 if len(runs)>5 else -.2),ncol=3,fontsize=8)


def _draw_amplitude(ax, samples):
    received,equalized = np.abs(samples).T
    finite = np.isfinite(received)&np.isfinite(equalized)
    if not finite.any():
        ax.text(.5,.5,'Sin muestras finitas de amplitud',ha='center',transform=ax.transAxes)
        return
    received,equalized = received[finite],equalized[finite]
    edges = np.linspace(0,max(received.max(),equalized.max(),1),31)
    ax.hist((received,equalized),bins=edges,density=True,histtype='step',linewidth=1.6,
            label=('Antes de ecualizar','Después de ecualizar'))
    ax.set(xlabel='Amplitud |I + jQ|',ylabel='Densidad estimada')
    ax.legend(fontsize=8)


def save_run_plots(folder, seed, metrics, samples=None):
    """Completa las figuras individuales a partir de las salidas del enlace."""
    if _missing(folder,'amplitud'):
        if samples is None:
            data = np.genfromtxt(folder/'constelacion.csv',delimiter=',',names=True,
                                 encoding='utf-8-sig',ndmin=1)
            samples = np.column_stack((data['rx_i']+1j*data['rx_q'],data['eq_i']+1j*data['eq_q']))
        _save(folder,'amplitud',lambda ax:_draw_amplitude(ax,samples))
    runs = {seed:metrics}
    _save(folder,'ber_etapas',lambda ax:_draw_ber(ax,runs))
    _save(folder,'per_intentos',lambda ax:_draw_per(ax,runs))


def save_series_plots(folder, runs, combined_ber):
    """Completa las figuras de la serie usando las métricas de sus repeticiones."""
    _save(folder,'ber_semillas',lambda ax:_draw_ber(ax,runs,combined_ber))
    _save(folder,'per_semillas',lambda ax:_draw_per(ax,runs))
    _save(folder,'coste_semillas',lambda ax:_draw_cost(ax,runs))
