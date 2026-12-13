"""Panel apaisado: python -m streamlit run app_proyecto_final.py"""
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import zipfile
import csv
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
                                         figures,received_text,received_image,trash_experiment)
from tdi.final_project.evaluation import simulate_series,DesignGoals
from tdi.final_project.help_text import FIELD_HELP,UI_HELP

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get('TDI_RESULTS_DIR', ROOT/'resultados/proyecto_final')).resolve()
SOURCE_FROM_TRIAL = 'Fuente del ensayo cargado'
RUN_DEFAULTS = {'trials':3, 'error_max':10., 'goodput_min':.1, 'latency_max':10000.}
st.set_page_config(page_title='Simulador de comunicaciones · TDI',layout='wide')
st.html('''<style>
[data-testid="stHeader"] {min-height:0!important;height:2.45rem!important;pointer-events:none;}
[data-testid="stToolbar"] {pointer-events:auto;}
[data-testid="stMainBlockContainer"] {padding: 2.45rem 1.2rem .4rem;}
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
.st-key-panel_enlace [data-testid="stVerticalBlock"] {gap:.14rem;}
.st-key-panel_enlace [data-testid="stHorizontalBlock"] {gap:.4rem;}
.st-key-panel_enlace [data-testid="stWidgetLabel"] {margin:0;min-height:.91rem;line-height:.95rem;}
.st-key-panel_enlace [data-testid="stNumberInputContainer"],
.st-key-panel_enlace [data-testid="stNumberInputContainer"] > div,
.st-key-panel_enlace [data-testid="stNumberInputContainer"] > div > div,
.st-key-panel_enlace [data-testid="stTextInputRootElement"] {min-height:0!important;height:1.75rem!important;}
.st-key-panel_enlace [data-testid="stCheckbox"] label {min-height:1.15rem!important;}
.st-key-panel_enlace [data-testid="stNumberInput"] input,
.st-key-panel_enlace [data-testid="stTextInput"] input {padding-block:0!important;height:1.65rem!important;}
.st-key-panel_enlace [data-testid="stColumn"] {min-width:0!important;}
.st-key-panel_enlace [data-testid="stWidgetLabel"] p {font-size:.76rem;line-height:1.05rem;}
.st-key-panel_enlace [data-baseweb="select"] > div,
.st-key-panel_enlace [data-baseweb="input"],
.st-key-panel_enlace [data-baseweb="base-input"] {min-height:0!important;height:1.82rem!important;}
.st-key-panel_enlace [data-baseweb="input"] input {height:1.7rem!important;}
.st-key-panel_enlace [data-baseweb="select"] > div > div {padding-top:0;padding-bottom:0;}
.st-key-panel_enlace [data-testid="stButton"] button {min-height:1.82rem;padding:.15rem .4rem;font-size:.81rem;}
.st-key-panel_enlace [data-baseweb="select"] input,
.st-key-panel_enlace [data-baseweb="input"] input,
.st-key-panel_enlace textarea {font-size:.78rem;padding-top:.28rem;padding-bottom:.28rem;}
.st-key-panel_enlace [data-testid="stNumberInputStepDown"],
.st-key-panel_enlace [data-testid="stNumberInputStepUp"] {display:none;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzone"] {padding:.25rem;gap:.2rem;min-height:2.1rem;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzoneInstructions"] {display:none;}
.st-key-panel_enlace [data-testid="stFileUploaderDropzone"] button {min-height:1.65rem;font-size:.73rem;}

.tdi-header {line-height:1.25;color:#124e78;}
.tdi-header strong {font-size:1.32rem;}
.tdi-header small {font-size:.77rem;color:#596b79;}
.st-key-panel_enlace .tdi-run-note {font-size:.73rem;color:#596b79;margin:.22rem 0;}

.st-key-panel_enlace .tdi-card {font-size:.78rem;line-height:1.18rem;font-weight:650;
 color:#124e78;background:#eaf2f8;padding:.15rem .35rem;border-radius:.25rem;}
.st-key-panel_enlace .tdi-constant {font-size:.71rem;line-height:1.1rem;color:#596b79;
 border:1px solid #d5dfe6;padding:.12rem .25rem;border-radius:.25rem;}
.st-key-panel_enlace .tdi-row {font-size:.8rem;font-weight:700;color:#124e78;
 border-bottom:1px solid #ccd9e3;margin:.12rem 0;}
@media (max-width:1450px) {
 [data-testid="stMainBlockContainer"] {padding:2.45rem .85rem .4rem;}
 [data-testid="stWidgetLabel"] p {font-size:.8rem;}
 [data-testid="stVerticalBlock"] {gap:.3rem;}
}
</style>''')


def set_defaults(config):
    values = config.to_dict()
    st.session_state['defaults'] = values
    for field,value in values.items():
        if field in ('taps','offset'):
            value = json.dumps(value)
        elif field=='generators':
            value = ','.join(value)
        st.session_state['cfg_'+field] = value


def reset_parameters():
    set_defaults(LinkConfig())
    st.session_state.update(RUN_DEFAULTS)
    st.session_state['src_kind'] = 'Texto'
    st.session_state['src_text'] = demo_text().data.decode('utf-8')
    st.session_state.pop('loaded_source', None)
    st.session_state['upload_version'] = st.session_state.get('upload_version', 0) + 1


def load_selected():
    try:
        selected = st.session_state.get('saved_choice')
        if selected is None:
            available = list_experiments(RESULTS)
            if not available:
                raise ValueError('No hay ensayos guardados para cargar')
            selected = available[0]
        source,config = load_experiment(selected)
        evaluation_file = selected/'evaluacion.json'
        if evaluation_file.exists():
            report = json.loads(evaluation_file.read_text(encoding='utf-8'))
            goals = report['goals']
            st.session_state.update(trials=report['trials'], error_max=100*goals['packet_error_max'],
                                    goodput_min=goals['goodput_min'], latency_max=goals['latency_max_symbols'])
        set_defaults(config)
        st.session_state['loaded_source'] = source
        st.session_state['src_kind'] = SOURCE_FROM_TRIAL
    except (OSError,ValueError,KeyError,TypeError) as error:
        st.session_state['notice'] = ('error',str(error))


heading, reset = st.columns([8, 2], vertical_alignment='center')
heading.html('<div class="tdi-header"><strong>Simulador de comunicaciones</strong><br>'
             '<small>Tratamiento Digital de la Información · Máster Universitario en Ingeniería de '
             'Telecomunicación · Universidad Miguel Hernández · Curso 2026–2027</small></div>')
reset.button('Restablecer parámetros', on_click=reset_parameters, key='reset_parameters',
             help=UI_HELP['reset'])
defaults = {**LinkConfig().to_dict(),**st.session_state.get('defaults',{})}


def select(label,field,options,disabled=False):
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
    return st.selectbox(label,options,index=options.index(defaults[field]) if defaults[field] in options else 0,
                        format_func=lambda value:names.get(value,value),key='cfg_'+field,help=FIELD_HELP[field],disabled=disabled)


def integer(label,field,minimum,maximum,disabled=False):
    return int(st.number_input(label,min_value=minimum,max_value=maximum,
                               value=defaults[field],step=1,key='cfg_'+field,help=FIELD_HELP[field],disabled=disabled))


setup,results_tab,history,help_tab = st.tabs(
    ['Configuración del sistema','Resultados','Ensayos','Guía'])


def decimal(label, field, minimum, maximum, step, format=None, disabled=False):
    return st.number_input(label, minimum, maximum, float(defaults[field]), step,
                           format=format, key='cfg_'+field, help=FIELD_HELP[field],
                           disabled=disabled)


def block(title, fixed=False):
    css = 'tdi-constant' if fixed else 'tdi-card'
    st.html(f'<div class="{css}">{escape(title)}</div>')


def lane(title):
    st.html(f'<div class="tdi-row">{escape(title)}</div>')


with setup, st.container(key='panel_enlace'):
    cfg = dict(defaults)
    lane('Transmisor →')
    source_col, packet_col, compression_col, code_col, interleave_col, modulation_col, pilot_col = st.columns(
        [1.70, .83, 1.12, 1.27, .86, 1, 1], gap='small')
    with source_col:
        block('T1 Fuente de información')
        choices = ['Texto','Imagen de ejemplo','Telemetría de ejemplo','Cargar imagen']
        if 'loaded_source' in st.session_state:
            choices.insert(0,SOURCE_FROM_TRIAL)
        source_choice = st.selectbox('Fuente', choices, key='src_kind', help=UI_HELP['source'])
        text_col,image_col = st.columns([1.25,1], gap='small')
        with text_col:
            text = st.text_area('Texto a transmitir', demo_text().data.decode('utf-8'), height=70,
                                key='src_text', help=UI_HELP['text'], disabled=source_choice!='Texto')
        with image_col:
            uploaded = st.file_uploader('Imagen', type=['png','jpg','jpeg','bmp'],
                                        key=f"src_image_{st.session_state.get('upload_version', 0)}",
                                        help=UI_HELP['upload'], disabled=source_choice!='Cargar imagen')
    with packet_col:
        block('T2 Paquetización')
        cfg['source_block_bytes'] = integer('Bytes originales','source_block_bytes',8,1024)
    with compression_col:
        block('T3 Codificación de fuente')
        cfg['compression'] = select('Compresión','compression',['none','huffman','arithmetic','lz77'])
        cfg['lz_window'] = integer('Ventana LZ77','lz_window',1,65535,disabled=cfg['compression']!='lz77')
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
            cfg['parity_bits'] = integer('Paridad r','parity_bits',2,8,disabled=cfg['coding'] not in ('hamming','secded'))
        with rs:
            cfg['rs_parity_bytes'] = integer('Paridad RS (B)','rs_parity_bytes',2,64,disabled=cfg['coding']!='reed_solomon')
        generators = st.text_input('Generadores G1,G2',','.join(defaults['generators']),
                                   key='cfg_generators',help=FIELD_HELP['generators'],
                                   disabled=cfg['coding']!='convolutional')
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

    lane('Canal de comunicaciones')
    scenario,coeff,off,noise,snr,period,doppler = st.columns([1.62,1.42,1.05,.75,1,1,1], gap='small')
    with scenario:
        cfg['channel'] = select('Escenario','channel',['known_flat','known_multipath','profile_epa',
            'profile_eva','profile_eva_mobile','hidden_fixed','hidden_slow','hidden_switch','hidden_profile'])
    public_taps = cfg['channel'].startswith('known_')
    profile = cfg['channel'].startswith('profile_') or cfg['channel']=='hidden_profile'
    with coeff:
        taps = st.text_input('Taps [I,Q]',json.dumps(defaults['taps']),key='cfg_taps',
                             help=FIELD_HELP['taps'],disabled=not public_taps)
    with off:
        offset = st.text_input('Offset [I,Q]',json.dumps(defaults['offset']),key='cfg_offset',help=FIELD_HELP['offset'])
    with noise:
        cfg['noise_enabled'] = st.checkbox('Añadir ruido',value=defaults['noise_enabled'],
                                           key='cfg_noise_enabled',help=FIELD_HELP['noise_enabled'])
    with snr:
        cfg['esn0_db'] = decimal('Es/N0 (dB)','esn0_db',-20.,80.,.5,disabled=not cfg['noise_enabled'])
    with period:
        cfg['symbol_period_ns'] = decimal('Período (ns)','symbol_period_ns',200.,2000.,50.,disabled=not profile)
    with doppler:
        cfg['doppler_hz'] = decimal('Doppler (Hz)','doppler_hz',0.,1000.,5.,
                                    disabled=cfg['channel']!='profile_eva_mobile')

    lane('Receptor →')
    estimation_col,eq_col,demod_col,decoding_col,end_col = st.columns([1.35,1.5,1.12,1.12,1.12], gap='small')
    with estimation_col:
        block('R1 Separación de pilotos y datos',fixed=True)
        block('R12 Estimación del canal')
        cfg['channel_estimator'] = select('Estimador','channel_estimator',['ls','ridge','kalman'])
        memory,regularization,kalman = st.columns([.82,1,1.08], gap='small')
        with memory:
            cfg['channel_memory'] = integer('Taps','channel_memory',1,16)
        with regularization:
            cfg['estimation_regularization'] = decimal('Peso MAP λ','estimation_regularization',0.,10000.,.1,
                                                       disabled=cfg['channel_estimator']!='ridge')
        with kalman:
            cfg['kalman_process_ratio'] = decimal('Q/R Kalman','kalman_process_ratio',0.,1.,.00001,'%.6f',
                                                   disabled=cfg['channel_estimator']!='kalman')
    with eq_col:
        block('R2 Ecualización')
        equalizers = ['direct','ls','zf','estimated_mmse','lms','nlms']
        if not cfg['channel'].startswith('hidden') and cfg['channel']!='profile_eva_mobile':
            equalizers.append('wiener_oracle')
        elif st.session_state.get('cfg_equalizer')=='wiener_oracle':
            st.session_state['cfg_equalizer'] = 'ls'
        cfg['equalizer'] = select('Ecualizador','equalizer',equalizers)
        adaptive = cfg['equalizer'] in ('lms','nlms')
        length,delay,step = st.columns(3,gap='small')
        with length:
            cfg['equalizer_length'] = integer('Longitud M','equalizer_length',1,64)
        with delay:
            cfg['delay'] = integer('Retardo D','delay',0,63)
        with step:
            cfg['step'] = decimal('Paso LMS/NLMS','step',.00001,1.99,.01,'%.5f',disabled=not adaptive)
    with demod_col:
        block('R3 Demodulación')
        convolutional = cfg['coding']=='convolutional'
        if not convolutional:
            st.session_state['cfg_decoder_decision'] = 'hard'
        cfg['decoder_decision'] = select('Decisión de Viterbi','decoder_decision',['hard','soft'],
                                         disabled=not convolutional)
        block('R13 Calibración LLR')
        cfg['calibration_symbols'] = integer('Pilotos reservados','calibration_symbols',8,512,
                                              disabled=cfg['decoder_decision']!='soft')
    with eq_col:
        tracking = adaptive and cfg['decoder_decision']=='hard'
        # Dibujar este control después de conocer la decisión en R3.
        if not tracking:
            st.session_state['cfg_decision_directed'] = False
        cfg['decision_directed'] = st.checkbox('Seguir en datos',value=defaults['decision_directed'],
            key='cfg_decision_directed',help=FIELD_HELP['decision_directed'],disabled=not tracking)
    with decoding_col:
        block('R4 Desaleatorización',fixed=True)
        block('R5 Desentrelazado',fixed=True)
        block('R6 Decodificación de canal')
        cfg['decision_depth'] = integer('Profundidad Viterbi','decision_depth',1,128,disabled=not convolutional)
    with end_col:
        for title in ('R7 Verificación de integridad','R8 Lectura de cabecera','R9 Decodificación de fuente',
                      'R10 Reensamblado','R11 Destino de información'):
            block(title,fixed=True)

    delivery_panel, series_panel = st.columns([1,1.13],gap='small')
    with delivery_panel:
        lane('Control de entrega y retransmisiones')
        mode,retries,feedback,wait = st.columns([1.65,1,1,1],
                                                        vertical_alignment='bottom',gap='small')
        with mode:
            cfg['delivery_mode'] = select('Modo de entrega','delivery_mode',['visualize','reliable'])
        arq = cfg['delivery_mode']=='reliable'
        with retries:
            cfg['max_retransmissions'] = integer('Reenvíos máx.','max_retransmissions',0,10,disabled=not arq)
        with feedback:
            cfg['feedback_symbols'] = integer('ACK/NACK (símbolos)','feedback_symbols',1,4096,disabled=not arq)
        with wait:
            cfg['turnaround_symbols'] = integer('Espera (símbolos)','turnaround_symbols',0,4096,disabled=not arq)

    with series_panel:
        lane('Semillas y límites de la serie')
        seed,count,error,goodput,latency = st.columns([1,1,1.18,1.15,1.25],
                                                              vertical_alignment='bottom',gap='small')
        with seed:
            cfg['seed'] = integer('Semilla inicial','seed',0,2**32-1)
        with count:
            trials = st.number_input('Repeticiones',3,20,RUN_DEFAULTS['trials'],key='trials',help=UI_HELP['trials'])
        with error:
            error_max = st.number_input('PER máx. (%)',0.,100.,RUN_DEFAULTS['error_max'],
                                        step=1.,key='error_max',help=UI_HELP['error_goal'])
        with goodput:
            goodput_min = st.number_input('Tasa útil mín.',0.,1e6,RUN_DEFAULTS['goodput_min'],
                                           step=.05,key='goodput_min',help=UI_HELP['goodput_goal'])
        with latency:
            latency_max = st.number_input('Latencia máx.',1.,1e8,RUN_DEFAULTS['latency_max'],
                                           step=100.,key='latency_max',help=UI_HELP['latency_goal'])

    note,one,many = st.columns([3.8,1,1.2],vertical_alignment='center',gap='small')
    with note:
        st.html('<p class="tdi-run-note">Una vez usa la semilla inicial. Varias semillas ejecuta la inicial y '
                'las siguientes, y compara sus medias con los límites.</p>')
    with one:
        submitted = st.button('Simular una vez',type='primary',width='stretch',key='run_once',
                              help=UI_HELP['run_once'])
    with many:
        repeated = st.button('Simular varias semillas',width='stretch',key='run_series',help=UI_HELP['run_series'])
    if submitted or repeated:
        try:
            if convolutional:
                cfg['generators'] = tuple(part.strip() for part in generators.split(','))
            if public_taps:
                cfg['taps'] = json.loads(taps)
            cfg['offset'] = json.loads(offset)
            configuration = LinkConfig.from_dict(cfg)
            if source_choice==SOURCE_FROM_TRIAL:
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
            if repeated:
                goals = DesignGoals(error_max/100,goodput_min,latency_max)
                with st.spinner('Simulando las semillas…'):
                    series = simulate_series(data,configuration,goals,int(trials))
                result = series[2][0]
            else:
                with st.spinner('Simulando la transmisión…'):
                    result = simulate(data,configuration)
                series = None
            st.session_state.update(result=result, series=series)
            st.session_state.pop('result_seed',None)
            st.toast('Simulación terminada. Consulta Resultados o guárdala en Ensayos.')
        except (ValueError,TypeError,OSError,np.linalg.LinAlgError) as error:
            st.error(str(error))

result = st.session_state.get('result')
series = st.session_state.get('series')
with results_tab:
    if series:
        report, seed_rows, runs = series
        goal_rows = []
        for label,key,goal_key,check in [
            ('PER (%)','packet_error_rate','packet_error_max','packet_error'),
            ('Tasa útil (bits/uso)','goodput_bits_per_use','goodput_min','goodput'),
            ('Latencia (símbolos)','latency_symbols','latency_max_symbols','latency'),
        ]:
            stats = report['summary'][key]
            scale = 100 if check=='packet_error' else 1
            goal_rows.append({'Métrica':label,'Media observada':scale*stats['mean'],
                              'Desviación':scale*stats['std_between_runs'],
                              'Límite':scale*report['goals'][goal_key],
                              'Cumple en la muestra':'Sí' if report['checks'][check] else 'No'})
        st.dataframe(goal_rows,hide_index=True)
        seed_table = [{'Semilla':row['seed'],'Paquetes':row['packets'],
                       'PER (%)':100*row['packet_error_rate'],
                       'Tasa útil (bits/uso)':row['goodput_bits_per_use'],
                       'Latencia (símbolos)':row['latency_symbols']} for row in seed_rows]
        st.dataframe(seed_table,height=150,hide_index=True)
        csv_data = StringIO()
        writer = csv.DictWriter(csv_data,fieldnames=seed_rows[0].keys())
        writer.writeheader()
        writer.writerows(seed_rows)
        st.download_button('Descargar CSV por semilla', csv_data.getvalue(),
                           file_name='semillas.csv',mime='text/csv')
        selected_seed = st.selectbox('Semilla para ver la reconstrucción y el diagnóstico',
                                     [run.config.seed for run in runs], key='result_seed',
                                     help=UI_HELP['result_seed'])
        result = next(run for run in runs if run.config.seed==selected_seed)
    if result is None:
        st.caption('Ejecuta una simulación desde Configuración del sistema.')
    else:
        m = result.metrics
        cols = st.columns(5)
        cols[0].metric('BER tras FEC',f"{m['ber_after_fec']:.3g}",help=UI_HELP['ber'])
        cols[1].metric('Paquetes incorrectos',f"{100*m['packet_error_rate']:.1f} %",help=UI_HELP['per'])
        cols[2].metric('Bits útiles / uso',f"{m['goodput_exact_blocks_bits_per_use']:.3f}",help=UI_HELP['goodput'])
        cols[3].metric('Retransmisiones',m.get('retransmissions',0),help=UI_HELP['retries'])
        cols[4].metric('Reconstrucción exacta','Sí' if m['exact_reconstruction'] else 'No',help=UI_HELP['exact'])
        st.caption(f'Semilla mostrada: {result.config.seed}.')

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

    if result is not None:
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

def trial_name(folder):
    try:
        meta = json.loads((folder/'experimento.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return folder.name
    label = meta.get('label',folder.name)
    identifier = folder.name.rsplit('_',1)[-1]
    if str(label).startswith('evaluacion_evaluacion_'):
        label = 'Repetición de una serie anterior'
    runs = meta.get('runs',1)
    suffix = f' · {runs} semillas' if runs>1 else ''
    return f'{label}{suffix} · {folder.name[:15]} · {identifier}'


def delete_selected():
    try:
        folder = st.session_state['saved_choice']
        st.session_state['last_removed'] = trash_experiment(RESULTS,folder)
        st.session_state['notice'] = ('success','Ensayo movido a la papelera.')
    except (OSError,ValueError,TypeError) as error:
        st.session_state['notice'] = ('error',str(error))


def undo_delete():
    try:
        removed, original = st.session_state['last_removed']
        if original.exists():
            raise ValueError('Ya existe una carpeta con el mismo nombre')
        removed.rename(original)
        del st.session_state['last_removed']
        st.session_state['saved_choice'] = original
        st.session_state['notice'] = ('success','Ensayo restaurado.')
    except (OSError,ValueError) as error:
        st.session_state['notice'] = ('error',str(error))


with history:
    saved = list_experiments(RESULTS)
    if st.session_state.get('saved_choice') not in saved:
        st.session_state['saved_choice'] = saved[0] if saved else None
    left,right = st.columns([1.2,2])
    with left:
        st.caption('Un ensayo es una simulación guardada. Puede contener una transmisión o una serie de semillas.')
        label = st.text_input('Nombre del ensayo','',placeholder='Ej.: imagen, canal fijo, QPSK',help=UI_HELP['label'])
        latest = st.session_state.get('result')
        if st.button('Guardar última simulación',disabled=latest is None):
            if not label.strip():
                st.warning('Escribe un nombre para identificar el ensayo.')
            else:
                try:
                    folder = save_experiment(latest,RESULTS,label.strip(),series=series)
                    st.session_state['saved_choice'] = folder
                    st.session_state['notice'] = ('success',f'Ensayo guardado: {label.strip()}')
                    st.rerun()
                except (OSError,ValueError) as error:
                    st.error(str(error))
        notice = st.session_state.pop('notice', None)
        if notice:
            if notice[0]=='success':
                st.success(notice[1])
            else:
                st.error(notice[1])
        st.caption(f'{len(saved)} ensayos guardados')
        selected = st.selectbox('Ensayo guardado',saved,format_func=trial_name,key='saved_choice',
                                disabled=not saved,help=UI_HELP['saved'])
        st.button('Cargar fuente y configuración',on_click=load_selected,disabled=not saved)
        if selected:
            @st.fragment
            def download_trial():
                if st.button('Preparar ZIP del ensayo',key='prepare_zip'):
                    try:
                        archive = BytesIO()
                        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zipped:
                            for file in selected.rglob('*'):
                                if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(selected):
                                    zipped.write(file,file.relative_to(selected))
                        st.download_button('Descargar ZIP',archive.getvalue(),file_name=selected.name+'.zip')
                    except OSError as error:
                        st.error(str(error))
            download_trial()
            st.button('Eliminar ensayo seleccionado', on_click=delete_selected)
        if 'last_removed' in st.session_state:
            st.button('Deshacer eliminación',on_click=undo_delete)
    with right:
        compared = st.multiselect('Comparar ensayos',saved,format_func=trial_name,help=UI_HELP['compare'])
        rows = []
        for folder in compared:
            try:
                metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8'))
                config = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))['config']
                evaluation_file = folder/'evaluacion.json'
                summary = json.loads(evaluation_file.read_text(encoding='utf-8'))['summary'] if evaluation_file.exists() else None
                rows.append({'Ensayo':trial_name(folder),'Modulación':config['modulation'],'FEC':config['coding'],
                             'PER (%)':100*(summary['packet_error_rate']['mean'] if summary else metrics['packet_error_rate']),
                             'Tasa útil':summary['goodput_bits_per_use']['mean'] if summary else metrics['goodput_exact_blocks_bits_per_use'],
                             'Latencia':summary['latency_symbols']['mean'] if summary else metrics['mean_packet_latency_symbols']})
            except (OSError,ValueError,KeyError) as error:
                st.warning(f'{folder.name}: {error}')
        if rows:
            st.dataframe(rows,height=240,hide_index=True)

with help_tab:
    manual = st.checkbox('Consultar el manual HTML completo',help=UI_HELP['manual'])
    if manual:
        components.html((ROOT/'docs/manual_proyecto_final.html').read_text(encoding='utf-8'),height=370,scrolling=True)
    else:
        st.caption('Cada campo tiene un signo ? con explicación local. Para más detalle, consulta o descarga el manual HTML.')
    a,b = st.columns(2)
    if not manual:
        a.markdown('''### Flujo de trabajo
1. Ajusta el enlace en **Configuración del sistema**.
2. Pulsa **Simular una vez** o **Simular varias semillas**.
3. Consulta la reconstrucción, las métricas y las gráficas en **Resultados**.
4. Guarda las simulaciones que quieras conservar en **Ensayos**.''')
        b.markdown('''### Para interpretar los resultados
- El coste incluye pilotos, guardas, redundancia y retorno.
- Los bloques grises o ? son información no entregada.
- Los perfiles publicados usan una adaptación documentada.
- El retorno es ideal y la sincronización se supone conocida.
- La evaluación es empírica; el receptor no consulta el original.''')
    st.download_button('Descargar manual HTML',(ROOT/'docs/manual_proyecto_final.html').read_bytes(),file_name='manual_proyecto_final.html',mime='text/html')
