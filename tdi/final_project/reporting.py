"""Exportación autocontenida y atómica de cada experimento."""
import csv
from datetime import datetime
import hashlib
from importlib.metadata import version,PackageNotFoundError
from io import BytesIO
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile
from uuid import uuid4
from zoneinfo import ZoneInfo
from zipfile import ZIP_DEFLATED,ZipFile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from .config import LinkConfig
from .sources import Source
from .modulation import constellation
from .diagnostic_plots import RUN_PLOTS,SERIES_PLOTS,save_run_plots,save_series_plots
from .result_views import aggregate_metrics,run_metrics,saved_runs


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')


def write_csv(path,rows):
    if not rows:
        return
    with path.open('w',newline='',encoding='utf-8-sig') as file:
        writer = csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def received_text(result):
    # Un bloque perdido conserva longitud. '?' indica borrado, no recepción.
    data = bytearray(result.reconstructed)
    for i,valid in enumerate(result.valid_bytes):
        if not valid:
            data[i] = ord('?')
    return bytes(data).decode('utf-8',errors='replace')


def received_image(result):
    pixels = np.frombuffer(result.reconstructed,dtype=np.uint8).copy().reshape(result.source.shape)
    pixels[~delivered_pixels(result)] = 128
    return pixels


def delivered_pixels(result):
    """Un píxel RGB se entrega sólo si sus tres componentes están disponibles."""
    mask = result.valid_bytes.reshape(result.source.shape)
    return mask.all(axis=-1) if mask.ndim==3 else mask


def figures(result):
    points,_ = constellation(result.config.modulation)
    fig,axes = plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for ax,column,title in zip(axes,(1,2),('Antes de ecualizar','Después de ecualizar')):
        samples = result.constellation[:,column]
        ax.scatter(samples.real,samples.imag,s=6,alpha=.25,label='Datos recibidos')
        ax.scatter(points.real,points.imag,marker='x',c='black',s=55,label='Constelación ideal')
        ax.set(xlabel='I',ylabel='Q',title=title,aspect='equal')
        ax.grid(alpha=.25)
    axes[0].legend(fontsize=8)
    output = {'constelacion':fig}
    fig,axes = plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
    p = result.packets
    axes[0].plot([r['packet'] for r in p],[r['errors_after_fec']/r['wire_bits'] for r in p],'.-')
    axes[0].set(xlabel='Paquete',ylabel='BER después de FEC (todos los intentos)',ylim=(0,1))
    mse = result.pilot_errors
    window = min(32,len(mse))
    smooth = np.convolve(mse,np.ones(window)/window,mode='valid') if window else []
    axes[1].plot(np.arange(len(smooth))+window-1,smooth)
    axes[1].set(xlabel='Piloto de entrenamiento acumulado',ylabel='Error cuadrático (media móvil)')
    for ax in axes:
        ax.grid(alpha=.25)
    output['errores'] = fig
    if getattr(result,'attempts',[]):
        fig,axes = plt.subplots(1,2,figsize=(10,3.8),layout='constrained')
        accepted = [r['delivered'] for r in p]
        axes[0].bar([r['packet'] for r in p],[r['attempts'] for r in p],
                    color=['tab:blue' if ok else 'tab:red' for ok in accepted])
        axes[0].set(xlabel='Paquete',ylabel='Intentos de transmisión',
                    title='Azul: entregado · rojo: borrado')
        axes[0].set_ylim(bottom=0)
        metrics = result.metrics
        pilots,guards = metrics['pilot_symbols'],metrics['guard_symbols']
        feedback = metrics['feedback_channel_uses']
        waiting = metrics['turnaround_channel_uses']
        data = metrics['forward_channel_uses']-pilots-guards
        axes[1].bar(['Datos','Pilotos','Guardas','ACK/NACK','Espera'],
                    [data,pilots,guards,feedback,waiting])
        axes[1].set(ylabel='Periodos de símbolo',title='Coste de todos los intentos')
        axes[1].tick_params(axis='x',labelrotation=25)
        for ax in axes:
            ax.grid(axis='y',alpha=.25)
        output['entrega'] = fig
    if result.source.kind=='image':
        original = np.frombuffer(result.source.data,dtype=np.uint8).reshape(result.source.shape)
        restored = received_image(result)
        delta = abs(original.astype(float)-restored.astype(float))
        if delta.ndim==3:
            delta = delta.mean(axis=-1)
        fig,axes = plt.subplots(1,3,figsize=(10,3.7),layout='constrained')
        for ax,a,title in zip(axes,(original,restored,delta),('Original','Recibida (gris: bloque perdido)','Diferencia visual')):
            ax.imshow(a if a.ndim==2 else a.astype(np.uint8),cmap='gray',vmin=0,vmax=255)
            ax.set_title(title,fontsize=9)
            ax.axis('off')
        output['imagen'] = fig
    return output


def code_provenance(root, destination):
    package = root/'tdi'
    files = list(package.rglob('*.py'))
    files += [root/name for name in ('app_proyecto_final.py','experiments/proyecto_final.py',
                                    'experiments/comparar_entrega.py','experiments/evaluar_diseno.py',
                                    'experiments/generar_manual.py','docs/manual_proyecto_final.html',
                                    'PROYECTO_FINAL.md','docs/cadena_proyecto_final.svg',
                                    'docs/unidades_proyecto_final.svg','requirements-proyecto-final.txt',
                                    'datos/proyecto_final/telemetria_prueba.csv',
                                    'datos/proyecto_final/quijote_prueba.txt') if (root/name).exists()]
    hashes = {}
    for path in files:
        relative = path.relative_to(root)
        data = path.read_bytes()
        hashes[relative.as_posix()] = hashlib.sha256(data).hexdigest()
        target = destination/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    def git(*args):
        try:
            return subprocess.check_output(['git','-c',f'safe.directory={root.as_posix()}',
                                            '-C',str(root),*args],stderr=subprocess.DEVNULL,text=True).strip()
        except (OSError,subprocess.CalledProcessError):
            return None
    packages = {}
    for name in ('numpy','scipy','matplotlib','Pillow','streamlit','scikit-dsp-comm','reedsolo'):
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return {'python':platform.python_version(),'platform':platform.platform(),'packages':packages,
            'git_commit':git('rev-parse','HEAD'),'working_tree_dirty':bool(git('status','--porcelain')),
            'code_sha256':hashes}


def save_experiment(result, base, label='ensayo', *, series=None):
    base = Path(base).resolve()
    base.mkdir(parents=True,exist_ok=True)
    safe_label = re.sub(r'[^\w-]+','_',label).strip('_')[:60] or 'experimento'
    now = datetime.now(ZoneInfo('Europe/Madrid'))
    name = f'{now:%Y%m%d_%H%M%S}_{safe_label}_{uuid4().hex[:6]}'
    staging = Path(tempfile.mkdtemp(prefix='.pendiente_',dir=base))
    # Si hay una interrupción queda la carpeta .pendiente_, identificable como incompleta.
    write_json(staging/'configuracion.json',{'schema':3,'config':result.config.to_dict()})
    write_json(staging/'canal.json',getattr(result,'channel_metadata',{}))
    write_json(staging/'fuente.json',result.source.metadata())
    (staging/'fuente.bin').write_bytes(result.source.data)
    (staging/'recibido.bin').write_bytes(result.reconstructed)
    np.save(staging/'bytes_decodificables.npy',result.valid_bytes,allow_pickle=False)
    np.save(staging/'bytes_entregados.npy',result.valid_bytes,allow_pickle=False)
    write_json(staging/'metricas.json',result.metrics)
    write_csv(staging/'metricas.csv',[result.metrics])
    write_csv(staging/'paquetes.csv',result.packets)
    write_csv(staging/'intentos.csv',getattr(result,'attempts',[]))
    write_csv(staging/'entrenamiento.csv',result.chunks)
    samples = result.constellation
    write_csv(staging/'constelacion.csv',[dict(index=i,tx_i=float(row[0].real),tx_q=float(row[0].imag),
        rx_i=float(row[1].real),rx_q=float(row[1].imag),eq_i=float(row[2].real),eq_q=float(row[2].imag))
        for i,row in enumerate(samples)])
    write_csv(staging/'pilotos.csv',[{'pilot':i,'squared_error':float(value)} for i,value in enumerate(result.pilot_errors)])
    if result.source.kind=='text':
        (staging/'original.txt').write_bytes(result.source.data)
        (staging/'recibido.txt').write_text(received_text(result),encoding='utf-8')
    elif result.source.kind=='image':
        original = np.frombuffer(result.source.data,dtype=np.uint8).reshape(result.source.shape)
        Image.fromarray(original).save(staging/'original.png')
        Image.fromarray(received_image(result)).save(staging/'recibida.png')
        mask = (~delivered_pixels(result)*255).astype(np.uint8)
        Image.fromarray(mask).save(staging/'bloques_perdidos.png')
    for title,fig in figures(result).items():
        fig.savefig(staging/f'{title}.png',dpi=180)
        fig.savefig(staging/f'{title}.pdf')
        plt.close(fig)
    metrics = run_metrics(staging)
    save_run_plots(staging,result.config.seed,metrics,result.constellation[:,1:3])
    root = Path(__file__).resolve().parents[2]
    provenance = code_provenance(root,staging/'codigo')
    write_json(staging/'entorno.json',provenance)
    (staging/'requirements-ejecucion.txt').write_text('\n'.join(f'{k}=={v}' for k,v in provenance['packages'].items() if v)+'\n',encoding='utf-8')
    if series is not None:
        report, rows, results = series
        summary_rows = []
        run_stats = {}
        for index, (row, run) in enumerate(zip(rows, results)):
            relative = '.'
            if index:
                folder = save_experiment(run, staging/'repeticiones', f'semilla_{run.config.seed}')
                relative = folder.relative_to(staging).as_posix()
            run_stats[run.config.seed] = run_metrics(staging/relative) if index else metrics
            summary_rows.append({**row, 'carpeta':relative})
        write_csv(staging/'ensayos.csv',summary_rows)
        write_json(staging/'evaluacion.json',report)
        save_series_plots(staging,run_stats,aggregate_metrics(list(run_stats.values()))['ber_after_fec'])
    write_json(staging/'experimento.json',{'schema':3,'label':label,'saved_at':now.isoformat(),
         'runs':1 if series is None else len(series[2]),
         'status':'complete','scatter_note':'Hasta 10000 muestras iniciales; resto de métricas usa todos los datos.',
         'delivery_mode':result.metrics.get('delivery_mode','visualize'),
         'feedback_model':'ideal_error_free' if result.metrics.get('delivery_mode')=='reliable' else 'none',
         'assumptions':['Sincronización y límites de trama conocidos','Escenarios Desconocido caracterizados mediante pilotos',
          'Es medio por símbolo de constelación = 1; ruido complejo E|w|²=N0',
          'Pilotos y guardas cuentan como usos; cabeceras/modelos/CRC cuentan en bits de trama',
          'En ARQ, retorno ideal; ACK/NACK y espera cuentan como periodos de símbolo',
          'CRC y estructura deciden la aceptación; el original sólo calcula métricas',
          'Bloque no entregado es borrado; nunca se repara con la fuente original']})
    final = base/name
    staging.rename(final)
    return final


def load_experiment(folder):
    folder = Path(folder)
    envelope = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))
    if envelope.get('schema') not in (1,2,3):
        raise ValueError('Versión de experimento no admitida')
    meta = json.loads((folder/'fuente.json').read_text(encoding='utf-8'))
    data = (folder/'fuente.bin').read_bytes()
    if hashlib.sha256(data).hexdigest()!=meta['sha256']:
        raise ValueError('La fuente guardada no coincide con su huella')
    source = Source(data,meta['kind'],tuple(meta['shape']),meta['name'])
    return source,LinkConfig.from_dict(envelope['config'])


def export_results_zip(folders):
    """Exporta la configuración inicial y las figuras de cada simulación seleccionada."""
    run_plots = ('constelacion','errores','entrega','imagen','original','recibida','bloques_perdidos',
                 *RUN_PLOTS)
    archive = BytesIO()
    with ZipFile(archive,'w',ZIP_DEFLATED) as zipped:
        for folder in folders:
            folder = folder.resolve()
            config = folder/'configuracion.json'
            if config.is_symlink():
                raise ValueError(f'La configuración debe estar dentro de {folder.name}.')
            seed = json.loads(config.read_text(encoding='utf-8'))['config']['seed']
            runs = saved_runs(folder,seed)
            zipped.write(config,f'{folder.name}/configuracion.json')
            for run_folder in runs.values():
                plot_names = (*run_plots,*SERIES_PLOTS) if run_folder==folder else run_plots
                relative = Path(folder.name)/run_folder.relative_to(folder)
                for stem in plot_names:
                    for extension in ('png','pdf'):
                        file = run_folder/f'{stem}.{extension}'
                        if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(folder):
                            zipped.write(file,(relative/file.name).as_posix())
    return archive.getvalue()


def list_experiments(base, *, on_permission_error=None):
    """Lista los ensayos legibles aunque alguna carpeta tenga permisos distintos."""
    try:
        entries = list(Path(base).iterdir())
    except FileNotFoundError:
        return []
    saved = []
    for folder in entries:
        if folder.name.startswith('.'):
            continue
        try:
            if folder.is_dir():
                with (folder/'experimento.json').open('rb'):
                    saved.append(folder)
        except (FileNotFoundError,NotADirectoryError):
            continue
        except PermissionError:
            if on_permission_error is not None:
                on_permission_error(folder)
    return sorted(saved,reverse=True)


def trash_experiment(base, folder):
    """Retira un ensayo de la lista moviéndolo a la papelera local."""
    base = Path(base).resolve()
    folder = Path(folder)
    if folder.parent.resolve() != base or folder not in list_experiments(folder.parent):
        raise ValueError('Selecciona un ensayo de la carpeta de resultados')
    if folder.resolve().parent != base or folder.is_symlink() or folder.is_junction():
        raise ValueError('El ensayo debe ser una carpeta local de resultados')
    trash = base/'.papelera'
    trash.mkdir(exist_ok=True)
    if trash.resolve().parent != base or trash.is_symlink() or trash.is_junction():
        raise ValueError('La papelera debe estar dentro de la carpeta de resultados')
    target = trash/f'{uuid4().hex[:8]}_{folder.name}'
    return folder.rename(target), base/folder.name
