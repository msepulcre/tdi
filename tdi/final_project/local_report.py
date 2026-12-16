"""Vista HTML de una simulación guardada, para abrir directamente en el navegador."""
from html import escape
import json
from urllib.parse import quote

from .channel import effective_esn0_db
from .help_text import UI_HELP
from .result_views import (
    CASE_CONDITIONS_NOTICE, RUN_PLOT_GROUPS, SERIES_PLOT_GROUP, aggregate_metrics,
    case_requirement_rows, last_channel_estimate, seed_rows, seed_summary, transmission_metrics,
)


STYLE = """
* { box-sizing: border-box; }
body { margin: 0; color: #233040; background: #fff; font: 15px/1.45 system-ui, sans-serif; }
main { max-width: 1800px; margin: auto; padding: 1.4rem clamp(1rem, 3vw, 2.5rem); }
h1, h2, h3 { color: #124e78; margin: 0 0 .55rem; }
h1 { font-size: 1.6rem; } h2 { font-size: 1.18rem; } h3 { font-size: 1.04rem; }
section, details, nav { margin: 1rem 0; }
a { color: #125986; } label, figcaption, .context { color: #546272; }
nav, .metric, details { border: 1px solid #d5dfe6; border-radius: .4rem; padding: .6rem .8rem; }
nav, .files { display: flex; flex-wrap: wrap; gap: .45rem 1rem; }
.metrics { display: grid; grid-template-columns: repeat(auto-fit, minmax(155px, 1fr)); gap: .55rem; }
.metric strong { display: block; font-size: 1.2rem; }
abbr[title] { cursor: help; font-size: .82em; }
.row { display: grid; gap: .8rem; grid-auto-columns: minmax(0, 1fr); grid-auto-flow: column; }
.row.two-plots { grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); }
figure { margin: 0; }
img { display: block; width: 100%; }
.preview img { width: auto; max-width: 100%; max-height: 260px; object-fit: contain; }
pre { overflow: auto; max-height: 12rem; white-space: pre-wrap; overflow-wrap: anywhere;
      margin: .25rem 0; padding: .6rem; border: 1px solid #d5dfe6; border-radius: .4rem; }
summary { cursor: pointer; }
.table { overflow-x: auto; }
table { border-collapse: collapse; }
th, td { border: 1px solid #d5dfe6; padding: .4rem .6rem; text-align: left; }
th { background: #eaf2f8; }
@media (max-width: 740px) { .row, .row.two-plots { display: flex; flex-direction: column; } }
"""

CSV_FILES = {
    'metricas.csv':'Métricas','paquetes.csv':'Paquetes','intentos.csv':'Intentos',
    'entrenamiento.csv':'Entrenamiento','constelacion.csv':'Constelación',
    'pilotos.csv':'Pilotos','ensayos.csv':'Resumen por semilla',
}


def _help(*keys):
    description = ' '.join(UI_HELP[key] for key in keys)
    return f' <abbr title="{escape(description)}">?</abbr>'


def _table(rows):
    headers = ''.join(f'<th scope="col">{escape(key)}</th>' for key in rows[0])
    cells = []
    for row in rows:
        contents = [f'{value:.4g}' if isinstance(value,float) else str(value) if value is not None else '—'
                    for value in row.values()]
        cells.append('<tr>' + ''.join(f'<td>{escape(value)}</td>' for value in contents) + '</tr>')
    return (f'<div class="table"><table><thead><tr>{headers}</tr></thead>'
            f'<tbody>{"".join(cells)}</tbody></table></div>')


def _cards(config, metrics, runs):
    cards = ''.join(f'<div class="metric">{escape(label)}{_help(key)}<strong>{escape(str(value))}</strong></div>'
                    for label,value,key in transmission_metrics(metrics,runs))
    html = f'<section><h2>Métricas de transmisión</h2><div class="metrics">{cards}</div></section>'
    rows,comparable = case_requirement_rows(config,runs)
    if rows:
        notice = '' if comparable else f'<p>{CASE_CONDITIONS_NOTICE}</p>'
        html += f'<section><h2>Requisitos del caso{_help("case_requirements")}</h2>{notice}{_table(rows)}</section>'
    return html


def _image(filename, label, caption=False):
    text = escape(label)
    url = quote(filename)
    legend = f'<figcaption>{text}</figcaption>' if caption else ''
    return f'<figure><a href="{url}"><img src="{url}" alt="{text}" loading="lazy"></a>{legend}</figure>'


def _plot_group(folder, title, stems, help_keys):
    images = ''.join(_image(f'{stem}.png',stem.replace('_',' '))
                     for stem in stems if (folder/f'{stem}.png').is_file())
    style = 'row two-plots' if len(stems)==2 else 'row'
    if not images:
        return ''
    return f'<section><h2>{title}{_help(*help_keys)}</h2><div class="{style}">{images}</div></section>'


def _run_contents(folder, result, metrics):
    config = result.config
    html = _cards(config,metrics,[metrics])
    if result.source.kind=='text':
        original = escape((folder/'original.txt').read_text(encoding='utf-8',errors='replace'))
        received = escape((folder/'recibido.txt').read_text(encoding='utf-8'))
        reconstruction = f'<div><h3>Original</h3><pre>{original}</pre></div><div><h3>Recibido</h3><pre>{received}</pre></div>'
    elif result.source.kind=='image':
        reconstruction = (_image('original.png','Original',caption=True)
                          + _image('recibida.png','Recibida · gris en bloques no entregados',caption=True))
    else:
        reconstruction = '<div class="files"><a href="fuente.bin">Original</a><a href="recibido.bin">Recibido</a></div>'
    html += (f'<section><h2>Reconstrucción{_help("reconstruction")}</h2><div class="row preview">{reconstruction}</div>'
             f'<p>Bytes entregados: {metrics["valid_bytes"]} / {metrics["source_bytes"]}. '
             f'Paquetes sin entregar por límite: {metrics.get("exhausted_packets",0)}.</p></section>')
    if metrics.get('diverged_chunks',0):
        html += '<p>Hay entrenamientos divergentes. Revisa los parámetros del receptor.</p>'
    html += ''.join(_plot_group(folder,*group) for group in RUN_PLOT_GROUPS)
    html += _plot_group(folder,'Imagen y diferencia',('imagen',),('image_difference',))
    taps,failed = last_channel_estimate(folder,config.channel_memory)
    note = f'<p>R2 no obtuvo una estimación en {failed} fragmento(s). El DFE siguió funcionando.</p>' if failed else ''
    estimate = _table(taps) if taps else '<p>Esta ejecución no contiene coeficientes del canal estimado.</p>'
    return html + f'<section><h2>Canal estimado{_help("channel_plot")}</h2>{note}{estimate}</section>'


def save_local_report(folder, label, result, metrics, runs):
    """Escribe la vista con enlaces relativos y las mismas figuras que las del panel."""
    config = result.config
    settings = config.to_dict()
    if config.channel.startswith('hidden'):
        settings.pop('taps')
        settings.pop('doppler_hz')
    parameters = escape(json.dumps(settings,ensure_ascii=False,indent=2))
    snr = f'Es/N₀ = {effective_esn0_db(config):.2f} dB' if config.noise_enabled else 'ruido desactivado'
    context = f'{result.source.name} · {len(result.source.data)} bytes · {config.modulation} · {config.coding} · {1000/config.symbol_period_ns:g} Msímbolos/s · {snr}'
    files = ''.join(f'<a href="{filename}">{title}</a>' for filename,title in CSV_FILES.items()
                    if (folder/filename).is_file())
    html = (f'<header><h1>{escape(label)}</h1><p class="context">{escape(context)}</p></header>'
            f'<details><summary>Ver configuración</summary><pre>{parameters}</pre></details>'
            f'<p class="files"><a href="configuracion.json">Configuración JSON</a>{files}</p>')
    if len(runs)>1:
        by_seed = {seed:run for seed,(run,_path) in runs.items()}
        html += f'<h2>Todas las semillas ({len(runs)})</h2>'
        html += _cards(config,aggregate_metrics(list(by_seed.values())),list(by_seed.values()))
        html += _plot_group(folder,*SERIES_PLOT_GROUP)
        rows = seed_rows(by_seed)
        html += f'<section><h2>Desglose por semilla</h2>{_table(rows)}</section>'
        html += f'<details><summary>Medias y dispersión entre semillas</summary>{_table(seed_summary(rows))}</details>'
        links = [f'<a href="{quote(path)}/resultados.html">Semilla {seed}</a>' if path!='.' else
                 f'<a href="#semilla">Semilla {seed}</a>' for seed,(_run,path) in runs.items()]
        html += f'<nav aria-label="Resultados individuales">{"".join(links)}</nav>'
    html += f'<h2 id="semilla">Semilla {config.seed}</h2>' + _run_contents(folder,result,metrics)
    (folder/'resultados.html').write_text(
        '<!doctype html><html lang="es"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(label)} · Resultados TDI</title><style>{STYLE}</style><main>{html}</main></html>',
        encoding='utf-8')
