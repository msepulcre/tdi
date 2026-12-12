"""Panel apaisado: python -m streamlit run app_proyecto_final.py"""
from io import BytesIO
import json
import os
from pathlib import Path
import zipfile
from html import escape
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import demo_text,demo_image,text_source,image_source
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import (save_experiment,load_experiment,list_experiments,
                                         figures,received_text,received_image)
from tdi.final_project.evaluation import evaluate_design,DesignGoals
from tdi.final_project.presets import presets
from tdi.final_project.help_text import FIELD_HELP,UI_HELP

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get('TDI_RESULTS_DIR',ROOT/'resultados/proyecto_final'))
st.set_page_config(page_title='TDI · Laboratorio de comunicaciones',layout='wide')
st.html('''<style>
[data-testid="stHeader"] {height:2.5rem;}
[data-testid="stMainBlockContainer"] {padding: 2rem 1.2rem .55rem;}
[data-testid="stVerticalBlock"] {gap: .45rem;}
[data-testid="stMetricValue"] {font-size: 1.45rem;}
[data-testid="stMetricLabel"] {font-size: .82rem;}
h2 {font-size:1.55rem!important; padding:.1rem 0 .25rem!important;}
h3 {font-size:1.05rem!important; padding:.15rem 0!important;}
[data-testid="stCaptionContainer"] {margin-bottom:0!important;}
[data-testid="stCaptionContainer"] p {font-size:.77rem; margin-bottom:.2rem;}
[data-testid="stTooltipIcon"] {position:relative;}
[data-testid="stTooltipIcon"] svg {opacity:0;}
[data-testid="stTooltipIcon"]::before {content:"?"; display:inline-flex; align-items:center;
 justify-content:center; width:15px; height:15px; border:1px solid currentColor;
 border-radius:50%; font:700 11px/1 sans-serif; position:absolute; inset:0;
 pointer-events:none;}
.st-key-panel_enlace [data-testid="stVerticalBlock"] {gap:.22rem;}
.st-key-panel_enlace [data-testid="stHorizontalBlock"] {gap:.4rem;}
.st-key-panel_enlace [data-testid="stWidgetLabel"] {margin:0;min-height:1rem;}
.st-key-panel_enlace [data-testid="stColumn"] {min-width:0!important;}
.st-key-panel_enlace [data-testid="stWidgetLabel"] p {font-size:.76rem;line-height:1.05rem;}
.st-key-panel_enlace [data-baseweb="select"] > div,
.st-key-panel_enlace [data-baseweb="input"] {min-height:1.85rem;}
.st-key-panel_enlace [data-baseweb="input"] input {height:1.85rem!important;}
.st-key-panel_enlace [data-baseweb="select"] > div {height:1.95rem!important;}
.st-key-panel_enlace [data-baseweb="select"] input,
.st-key-panel_enlace [data-baseweb="input"] input,
.st-key-panel_enlace textarea {font-size:.78rem;padding-top:.28rem;padding-bottom:.28rem;}
.st-key-panel_enlace [data-testid="stNumberInputStepDown"],
.st-key-panel_enlace [data-testid="stNumberInputStepUp"] {display:none;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzone"] {padding:.25rem;gap:.2rem;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzoneInstructions"] {display:none;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzone"] button {min-height:1.65rem;font-size:.73rem;}
.st-key-panel_enlace [data-testid="stForm"] {padding:.35rem .5rem;border-color:transparent;}
.st-key-panel_enlace .tdi-card {font-size:.78rem;line-height:1.18rem;font-weight:650;
 color:#124e78;background:#eaf2f8;padding:.15rem .35rem;border-radius:.25rem;}
.st-key-panel_enlace .tdi-constant {font-size:.71rem;line-height:1.1rem;color:#596b79;
 border:1px solid #d5dfe6;padding:.12rem .25rem;border-radius:.25rem;}
.st-key-panel_enlace .tdi-row {font-size:.8rem;font-weight:700;color:#124e78;
 border-bottom:1px solid #ccd9e3;margin:.12rem 0;}
@media (max-width:1450px) {
 [data-testid="stMainBlockContainer"] {padding:2rem .85rem .5rem;}
 [data-testid="stWidgetLabel"] p {font-size:.8rem;}
 [data-testid="stVerticalBlock"] {gap:.3rem;}
}
</style>''')


def set_defaults(config):
    values = config.to_dict()
    st.session_state['defaults'] = values
    # Asignar desde el callback actualiza también los widgets del navegador;
    # Las claves se actualizan antes de que los controles se vuelvan a dibujar.
    for field,value in values.items():
        if field in ('taps','offset'):
            value = json.dumps(value)
        elif field=='generators':
            value = ','.join(value)
        st.session_state['cfg_'+field] = value


def apply_preset():
    set_defaults(presets()[st.session_state['preset_choice']])


def load_selected():
    try:
        selected = st.session_state.get('saved_choice')
        if selected is None:
            available = list_experiments(RESULTS)
            if not available:
                raise ValueError('No hay ensayos guardados para cargar')
            selected = available[0]
        source,config = load_experiment(selected)
        set_defaults(config)
        st.session_state['loaded_source'] = source
        st.session_state['src_kind'] = 'Fuente del experimento cargado'
    except (OSError,ValueError,KeyError,TypeError) as error:
        st.session_state['notice'] = str(error)


title,preset,apply = st.columns([2.5,2,1],vertical_alignment='bottom')
title.markdown('## Simulador del enlace TDI')
with preset:
    st.selectbox('Punto de partida',list(presets()),key='preset_choice',help=UI_HELP['preset'])
with apply:
    st.button('Aplicar punto de partida',on_click=apply_preset,width='stretch')
defaults = {**LinkConfig().to_dict(),**st.session_state.get('defaults',{})}


def select(label,field,options):
    names = {'none':'Desactivado','huffman':'Huffman','arithmetic':'Aritmética','lz77':'LZ77',
             'hamming':'Hamming','secded':'SECDED (ensayo antiguo)','convolutional':'Convolucional',
             'reed_solomon':'Reed–Solomon','kalman':'Kalman','zf':'ZF estimado',
             'known_flat':'Conocido · sin memoria','known_multipath':'Conocido · multitrayecto',
             'hidden_fixed':'Oculto · fijo','hidden_slow':'Oculto · cambio lento',
             'hidden_switch':'Oculto · cambio brusco','hidden_profile':'Oculto · perfil extendido',
             'profile_epa':'EPA · perfil publicado','profile_eva':'EVA · perfil publicado',
             'profile_eva_mobile':'EVA · Doppler aproximado','direct':'Calibrado, sin ecualización',
             'ls':'Ecualizador LS','lms':'LMS','nlms':'NLMS','hard':'Dura','soft':'Blanda · LLR',
             'ridge':'MAP con previa gaussiana','estimated_mmse':'MMSE · canal estimado',
             'wiener_oracle':'Wiener · referencia ideal','visualize':'Visualizar errores',
             'reliable':'CRC y retransmisiones'}
    if field=='channel_estimator':
        names['ls'] = 'Mínimos cuadrados (LS)'
    return st.selectbox(label,options,index=options.index(defaults[field]),
                        format_func=lambda value:names.get(value,value),key='cfg_'+field,help=FIELD_HELP[field])


def integer(label,field,minimum,maximum):
    return int(st.number_input(label,min_value=minimum,max_value=maximum,
                               value=defaults[field],step=1,key='cfg_'+field,help=FIELD_HELP[field]))


setup,destination,diagnostics,history,evaluation,help_tab = st.tabs(
    ['Configurar','Destino','Diagnóstico','Ensayos','Evaluar','Guía'])
def decimal(label, field, minimum, maximum, step, format=None):
    return st.number_input(label, minimum, maximum, float(defaults[field]), step,
                           format=format, key='cfg_'+field, help=FIELD_HELP[field])


def block(title, fixed=False):
    css = 'tdi-constant' if fixed else 'tdi-card'
    st.html(f'<div class="{css}">{escape(title)}</div>')


def lane(title):
    st.html(f'<div class="tdi-row">{escape(title)}</div>')


with setup, st.container(key='panel_enlace'):
    with st.form('transmission'):
        cfg = dict(defaults)
        lane('Transmisor →')
        source_col, packet_col, compression_col, code_col, interleave_col, modulation_col, pilot_col = st.columns(
            [1.70, .83, 1.12, 1.27, .86, 1, 1], gap='small')
        with source_col:
            block('T1 Fuente de información')
            choices = ['Texto','Imagen de ejemplo','Telemetría de ejemplo','Cargar imagen']
            if 'loaded_source' in st.session_state:
                choices.insert(0,'Fuente del experimento cargado')
            source_choice = st.selectbox('Fuente', choices, key='src_kind', help=UI_HELP['source'])
            text_col,image_col = st.columns([1.25,1], gap='small')
            with text_col:
                text = st.text_area('Texto a transmitir', demo_text().data.decode('utf-8'), height=70,
                                    key='src_text', help=UI_HELP['text'])
            with image_col:
                uploaded = st.file_uploader('Imagen', type=['png','jpg','jpeg','bmp'],
                                            key='src_image', help=UI_HELP['upload'])
        with packet_col:
            block('T2 Paquetización')
            cfg['source_block_bytes'] = integer('Bytes originales','source_block_bytes',8,1024)
        with compression_col:
            block('T3 Codificación de fuente')
            cfg['compression'] = select('Compresión','compression',['none','huffman','arithmetic','lz77'])
            cfg['lz_window'] = integer('Ventana LZ77','lz_window',1,65535)
            block('T4 Inserción de cabecera', fixed=True)
            block('T5 Control de integridad', fixed=True)
        with code_col:
            block('T6 Codificación de canal')
            options = ['none','hamming','reed_solomon','convolutional']
            if defaults['coding']=='secded':
                options.append('secded')
            cfg['coding'] = select('Código corrector','coding',options)
            parity,rs = st.columns(2, gap='small')
            with parity:
                cfg['parity_bits'] = integer('Paridad r','parity_bits',2,8)
            with rs:
                cfg['rs_parity_bytes'] = integer('Paridad RS (B)','rs_parity_bytes',2,64)
            generators = st.text_input('Generadores G1,G2',','.join(defaults['generators']),
                                       key='cfg_generators',help=FIELD_HELP['generators'])
        with interleave_col:
            block('T7 Entrelazado')
            cfg['interleaver_rows'] = integer('Filas','interleaver_rows',1,64)
            block('T8 Aleatorización', fixed=True)
        with modulation_col:
            block('T9 Modulación')
            cfg['modulation'] = select('Constelación','modulation',['BPSK','QPSK','16-QAM'])
            block('T10 Fragmentación')
            cfg['pilot_interval'] = integer('Símbolos de datos máx.','pilot_interval',8,65536)
        with pilot_col:
            block('T11 Pilotos y guardas')
            cfg['pilot_symbols'] = integer('Pilotos por fragmento','pilot_symbols',8,4096)
            block('Guardas calculadas', fixed=True)

        lane('Receptor ← canal de comunicaciones')
        end_col, decoding_col, demod_col, eq_col, estimation_col, channel_col = st.columns(
            [1.1,1.17,1.15,1.3,1.25,2.1], gap='small')
        with end_col:
            for title in ('R11 Destino de información','R10 Reensamblado','R9 Decodificación de fuente',
                          'R8 Lectura de cabecera','R7 Verificación de integridad'):
                block(title, fixed=True)
        with decoding_col:
            block('R6 Decodificación de canal')
            cfg['decision_depth'] = integer('Profundidad Viterbi','decision_depth',1,128)
            block('R5 Desentrelazado', fixed=True)
            block('R4 Desaleatorización', fixed=True)
        with demod_col:
            block('R3 Demodulación')
            cfg['decoder_decision'] = select('Decisión de Viterbi','decoder_decision',['hard','soft'])
            block('R13 Calibración LLR')
            cfg['calibration_symbols'] = integer('Pilotos reservados','calibration_symbols',8,512)
        with eq_col:
            block('R2 Ecualización')
            cfg['equalizer'] = select('Ecualizador','equalizer',
                ['direct','ls','zf','estimated_mmse','lms','nlms','wiener_oracle'])
            length,delay = st.columns(2, gap='small')
            with length:
                cfg['equalizer_length'] = integer('Longitud M','equalizer_length',1,64)
            with delay:
                cfg['delay'] = integer('Retardo D','delay',0,63)
            cfg['step'] = decimal('Paso LMS/NLMS','step',.00001,1.99,.01,'%.5f')
            cfg['decision_directed'] = st.checkbox('Seguir en datos',value=defaults['decision_directed'],
                key='cfg_decision_directed',help=FIELD_HELP['decision_directed'])
        with estimation_col:
            block('R12 Estimación del canal')
            cfg['channel_estimator'] = select('Estimador','channel_estimator',['ls','ridge','kalman'])
            memory,regularization = st.columns(2, gap='small')
            with memory:
                cfg['channel_memory'] = integer('Taps','channel_memory',1,16)
            with regularization:
                cfg['estimation_regularization'] = decimal('Peso MAP λ','estimation_regularization',0.,10000.,.1)
            cfg['kalman_process_ratio'] = decimal('Q/R de Kalman','kalman_process_ratio',0.,1.,.00001,'%.6f')
            block('R1 Separación de pilotos y datos', fixed=True)
        with channel_col:
            block('Canal de comunicaciones')
            scenario,noise = st.columns([1.7,1])
            with scenario:
                cfg['channel'] = select('Escenario','channel',['known_flat','known_multipath','profile_epa',
                    'profile_eva','profile_eva_mobile','hidden_fixed','hidden_slow','hidden_switch','hidden_profile'])
            with noise:
                cfg['esn0_db'] = decimal('Es/N0 (dB)','esn0_db',-20.,80.,.5)
            coeff,off = st.columns([1.7,1])
            with coeff:
                taps = st.text_input('Taps [I,Q]',json.dumps(defaults['taps']),key='cfg_taps',help=FIELD_HELP['taps'])
            with off:
                offset = st.text_input('Offset [I,Q]',json.dumps(defaults['offset']),key='cfg_offset',help=FIELD_HELP['offset'])
            period,doppler = st.columns(2)
            with period:
                cfg['symbol_period_ns'] = decimal('Período (ns)','symbol_period_ns',200.,2000.,50.)
            with doppler:
                cfg['doppler_hz'] = decimal('Doppler (Hz)','doppler_hz',0.,1000.,5.)
            cfg['noise_enabled'] = st.checkbox('Añadir ruido',value=defaults['noise_enabled'],
                                               key='cfg_noise_enabled',help=FIELD_HELP['noise_enabled'])

        lane('Control de entrega y retransmisiones')
        mode,retries,feedback,wait,seed,send = st.columns([1.6,1,1,1,1,1],vertical_alignment='bottom')
        with mode:
            cfg['delivery_mode'] = select('Modo de entrega','delivery_mode',['visualize','reliable'])
        with retries:
            cfg['max_retransmissions'] = integer('Reenvíos máx.','max_retransmissions',0,10)
        with feedback:
            cfg['feedback_symbols'] = integer('ACK/NACK (símbolos)','feedback_symbols',1,4096)
        with wait:
            cfg['turnaround_symbols'] = integer('Espera (símbolos)','turnaround_symbols',0,4096)
        with seed:
            cfg['seed'] = integer('Semilla','seed',0,2**32-1)
        with send:
            submitted = st.form_submit_button('Transmitir',type='primary',width='stretch')
        if submitted:
            try:
                cfg['generators'] = tuple(part.strip() for part in generators.split(','))
                cfg['taps'],cfg['offset'] = json.loads(taps),json.loads(offset)
                configuration = LinkConfig.from_dict(cfg)
                if source_choice=='Fuente del experimento cargado':
                    data = st.session_state['loaded_source']
                elif source_choice=='Texto':
                    data = text_source(text)
                elif source_choice=='Imagen de ejemplo':
                    data = demo_image()
                elif source_choice=='Telemetría de ejemplo':
                    data = text_source((ROOT/'datos/proyecto_final/telemetria_prueba.csv').read_text(encoding='utf-8'))
                else:
                    if uploaded is None:
                        raise ValueError('Selecciona una imagen')
                    with Image.open(uploaded) as image:
                        data = image_source(image)
                with st.spinner('Transmitiendo y recibiendo…'):
                    st.session_state['result'] = simulate(data,configuration)
                st.session_state.pop('saved_path',None)
                st.session_state.pop('evaluation',None)
                st.rerun()
            except (ValueError,TypeError,OSError,np.linalg.LinAlgError) as error:
                st.error(str(error))

result = st.session_state.get('result')
with destination:
    if result is None:
        st.caption('Configura el enlace y pulsa Transmitir.')
    else:
        m = result.metrics
        cols = st.columns(5)
        cols[0].metric('BER tras FEC',f"{m['ber_after_fec']:.3g}",help=UI_HELP['ber'])
        cols[1].metric('Paquetes incorrectos',f"{100*m['packet_error_rate']:.1f} %",help=UI_HELP['per'])
        cols[2].metric('Bits útiles / uso',f"{m['goodput_exact_blocks_bits_per_use']:.3f}",help=UI_HELP['goodput'])
        cols[3].metric('Retransmisiones',m.get('retransmissions',0),help=UI_HELP['retries'])
        cols[4].metric('Reconstrucción exacta','Sí' if m['exact_reconstruction'] else 'No',help=UI_HELP['exact'])
        st.caption('Resultado de la última transmisión: cambiar controles prepara el siguiente ensayo y conserva estos resultados.')

    if result is not None:
        left,right = st.columns(2)
        if result.source.kind=='text':
            left.text_area('Original',result.source.data.decode('utf-8',errors='replace'),height=210,disabled=True,help=UI_HELP['text'])
            right.text_area('Recibido (? = bloque perdido o rechazado)',received_text(result),height=210,disabled=True,help=UI_HELP['text'])
        elif result.source.kind=='image':
            left.image(np.frombuffer(result.source.data,dtype=np.uint8).reshape(result.source.shape),caption='Original',width=280)
            right.image(received_image(result),caption='Recibida: gris en bloques no entregados',width=280)
        st.caption(f"Bytes entregados: {result.metrics['valid_bytes']} / {result.metrics['source_bytes']}. "
                   f"Paquetes sin entregar por límite: {result.metrics.get('exhausted_packets',0)}.")
        if result.metrics['diverged_chunks'] or result.metrics.get('calibration_failed_chunks',0):
            st.warning('Hay entrenamientos divergentes o calibraciones inválidas. Revisa pilotos y parámetros del receptor.')

with diagnostics:
    if result is None:
        st.info('Las gráficas aparecerán tras transmitir.')
    else:
        choices = {'Constelación':'constelacion','Errores y aprendizaje':'errores','Entrega y coste':'entrega',
                   'Canal estimado':'channel'}
        if result.source.kind=='image':
            choices['Imagen y diferencia'] = 'imagen'
        view = st.selectbox('Vista de diagnóstico',list(choices),help=UI_HELP['diagnostic'])
        chart,details = st.columns([3,1])
        if choices[view]=='channel':
            last = result.chunks[-1]
            rows = [{'tap':i,'I':last.get(f'estimated_h{i}_i'),'Q':last.get(f'estimated_h{i}_q')}
                    for i in range(result.config.channel_memory)]
            chart.dataframe(rows,height=250,hide_index=True)
            meta = getattr(result,'channel_metadata',{})
            if meta.get('paths'):
                details.caption(f"Perfil {meta['profile']}: adaptación discreta de una tabla publicada.")
                details.link_button('Fuente del perfil',meta['source'])
        else:
            for name,fig in figures(result).items():
                if name==choices[view]:
                    chart.pyplot(fig,width=820)
                plt.close(fig)
        details.metric('Usos totales',result.metrics['channel_uses'],help=UI_HELP['uses'])
        details.metric('Latencia media / paquete',f"{result.metrics.get('mean_packet_latency_symbols',0):.0f} símbolos",help=UI_HELP['latency'])
        details.metric('Fallos de CRC',result.metrics.get('crc_failed_attempts',result.metrics['crc_failed_packets']),help=UI_HELP['crc'])
        details.caption('MSE de entrenamiento; en LLR la ganancia y el ruido se estiman con pilotos reservados. '
                        'Los parámetros del canal oculto no se revelan.')

with history:
    saved = list_experiments(RESULTS)
    if saved and st.session_state.get('saved_choice') not in saved:
        st.session_state['saved_choice'] = saved[0]
    left,right = st.columns([1,2])
    with left:
        st.selectbox('Selecciona un experimento',saved,format_func=lambda p:p.name,key='saved_choice',disabled=not saved,help=UI_HELP['saved'])
        st.button('Cargar fuente y configuración',on_click=load_selected,disabled=not saved)
        label = st.text_input('Nombre del ensayo','experimento',help=UI_HELP['label'])
        if st.button('Guardar experimento con CSV y gráficas',disabled=result is None):
            try:
                st.session_state['saved_path'] = save_experiment(result,RESULTS,label)
                st.rerun()
            except (OSError,ValueError) as error:
                st.error(str(error))
        if st.session_state.get('notice'):
            st.error(st.session_state.pop('notice'))
        path = st.session_state.get('saved_path')
        if path:
            archive = BytesIO()
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zipped:
                for file in path.rglob('*'):
                    if file.is_file():
                        zipped.write(file,file.relative_to(path))
            st.download_button('Descargar ensayo completo (ZIP)',archive.getvalue(),file_name=path.name+'.zip')
            st.caption(f'Guardado: {path.name}')
    with right:
        compared = st.multiselect('Comparar experimentos',saved,format_func=lambda p:p.name,help=UI_HELP['compare'])
        rows = []
        for folder in compared:
            metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8'))
            cfg_saved = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))['config']
            rows.append({'Ensayo':folder.name,'Modulación':cfg_saved['modulation'],'FEC':cfg_saved['coding'],
                         'Decisión':cfg_saved.get('decoder_decision','hard'),
                         'Error paquete':metrics['packet_error_rate'],
                         'Bits útiles/uso':metrics['goodput_exact_blocks_bits_per_use'],
                         'Reenvíos':metrics.get('retransmissions',0)})
        if rows:
            st.dataframe(rows,height=240,hide_index=True)
        elif result is not None:
            st.dataframe(result.packets,height=240,hide_index=True)
            st.caption('Paquetes de la transmisión actual. El ZIP incluye intentos, entrenamientos y todos los datos de las gráficas.')

with evaluation:
    a,b,c,d = st.columns(4)
    trials = a.number_input('Semillas independientes',3,20,3,help=UI_HELP['trials'])
    error_max = b.number_input('Error de paquete máximo (media)',0.,1.,.1,step=.01,help=UI_HELP['error_goal'])
    goodput_min = c.number_input('Bits útiles/uso mínimos (media)',0.,1e6,.1,step=.05,help=UI_HELP['goodput_goal'])
    latency_max = d.number_input('Latencia máxima (media, símbolos)',1.,1e8,10000.,step=100.,help=UI_HELP['latency_goal'])
    if st.button('Evaluar configuración ejecutada',disabled=result is None):
        try:
            progress = st.progress(0)
            report,folder = evaluate_design(result.source,result.config,DesignGoals(error_max,goodput_min,latency_max),
                int(trials),RESULTS,lambda completed,total:progress.progress(completed/total))
            progress.empty()
            st.session_state['evaluation'] = (report,folder)
        except (ValueError,OSError) as error:
            st.error(str(error))
    if 'evaluation' in st.session_state:
        report,folder = st.session_state['evaluation']
        rows = []
        for label,key,goal_key,check in [('Error de paquete','packet_error_rate','packet_error_max','packet_error'),
              ('Bits útiles/uso','goodput_bits_per_use','goodput_min','goodput'),
              ('Latencia (símbolos)','latency_symbols','latency_max_symbols','latency')]:
            stats = report['summary'][key]
            rows.append({'Métrica':label,'Media observada':stats['mean'],'Desviación entre semillas':stats['std_between_runs'],
                         'Objetivo':report['goals'][goal_key],'Cumple en la muestra':report['checks'][check]})
        st.dataframe(rows,height=150,hide_index=True)
        st.caption(report['note'])
        st.download_button('CSV de evaluación',(folder/'ensayos.csv').read_bytes(),file_name='evaluacion.csv')
    else:
        st.caption('Se evalúa la última configuración transmitida, se guardan todos los ensayos y se comparan medias observadas. '
                   'Cero errores en una muestra no demuestra una probabilidad de error nula.')

with help_tab:
    manual = st.checkbox('Consultar el manual HTML completo',help=UI_HELP['manual'])
    if manual:
        components.html((ROOT/'docs/manual_proyecto_final.html').read_text(encoding='utf-8'),height=370,scrolling=True)
    else:
        st.caption('Cada campo tiene un signo ? con explicación local. Para más detalle, consulta o descarga el manual HTML.')
    a,b = st.columns(2)
    if not manual:
        a.markdown('''### Flujo de trabajo
1. Configura fuente, transmisor, canal, receptor y entrega.
2. Pulsa **Transmitir** y comprueba el destino.
3. Usa **Diagnóstico** para explicar lo observado.
4. Guarda el ensayo y compara alternativas en **Ensayos**.
5. Comprueba los objetivos con varias semillas en **Evaluar**.''')
        b.markdown('''### Para interpretar los resultados
- El coste incluye pilotos, guardas, redundancia y retorno.
- Los bloques grises o ? son información no entregada.
- Los perfiles publicados usan una adaptación documentada.
- El retorno es ideal y la sincronización se supone conocida.
- La evaluación es empírica; el receptor no consulta el original.''')
    st.download_button('Descargar manual HTML',(ROOT/'docs/manual_proyecto_final.html').read_bytes(),file_name='manual_proyecto_final.html',mime='text/html')
