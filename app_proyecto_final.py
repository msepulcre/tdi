"""Panel apaisado: python -m streamlit run app_proyecto_final.py"""
import csv
from datetime import datetime
from html import escape
from io import StringIO
import json
import os
from pathlib import Path
import numpy as np
from PIL import Image
import streamlit as st
from tdi.final_project.config import LinkConfig
from tdi.final_project.channel import CASE_OPERATING_CONDITIONS,CASE_RATES,effective_esn0_db
from tdi.final_project.sources import demo_text,demo_image,text_source,image_source
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import (export_results_zip,save_experiment,load_experiment,list_experiments,
                                         trash_experiment)
from tdi.final_project.evaluation import simulate_series
from tdi.final_project.diagnostic_plots import save_run_plots,save_series_plots
from tdi.final_project.help_text import FIELD_HELP,UI_HELP
from tdi.final_project.result_views import aggregate_metrics,case_requirement_checks,run_metrics,saved_runs

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get('TDI_RESULTS_DIR', ROOT/'resultados/proyecto_final')).resolve()
SOURCE_FROM_TRIAL = 'Fuente de la simulación cargada'
RUN_DEFAULTS = {'trials':1, 'simulation_name':''}
SETUP = 'Configuración del sistema'
RESULTS_TAB = 'Resultados'
HISTORY = 'Simulaciones realizadas'
GUIDE = 'Guía'
PANEL_EQUALIZERS = ('direct','ls','zf','estimated_mmse','lms','dfe','wiener_oracle')
INTERNAL_CONFIG_FIELDS = {'decoder_decision','calibration_symbols','legacy_case_model'}
CHANNEL_LABELS = {
    'known_flat': 'Plano',
    'known_multipath': 'Multitrayecto',
    'reference_case_a': 'Multitrayecto · caso A',
    'profile_epa': 'EPA · perfil publicado',
    'profile_eva': 'EVA · perfil publicado',
    'profile_eva_mobile': 'EVA · Doppler aproximado',
    'reference_case_b': 'EVA publicado · caso B',
    'reference_case_c': 'EPA publicado · caso C',
    'hidden_case_a': 'Desconocido · caso A',
    'hidden_case_b': 'Desconocido · caso B',
    'hidden_case_c': 'Desconocido · caso C',
    'hidden_fixed': 'Desconocido · prueba 1',
    'hidden_slow': 'Desconocido · prueba 2',
    'hidden_switch': 'Desconocido · prueba 3',
    'hidden_profile': 'Desconocido · prueba 4',
}
PANEL_CHANNELS = (
    'known_flat','known_multipath',
    'reference_case_a','hidden_case_a',
    'reference_case_b','hidden_case_b',
    'reference_case_c','hidden_case_c',
)
PANEL_PROFILE_SETTINGS = {
    'reference_case_b': {'doppler_hz': 0.},
    'reference_case_c': {'doppler_hz': 0.},
}
st.set_page_config(page_title='Simulador de comunicaciones · TDI',layout='wide')
st.html('''<style>
[data-testid="stHeader"] {min-height:0!important;height:2.45rem!important;pointer-events:none;}
[data-testid="stToolbar"] {pointer-events:auto;}
[data-testid="stMainBlockContainer"] {padding: 2.45rem 1.2rem .4rem;}
[data-testid="stVerticalBlock"] {gap: .45rem;}
[data-testid="stMetricValue"] {font-size: 1.45rem;}
[data-testid="stMetricLabel"] {font-size: .82rem;}
[data-testid="stHeading"] h2 {font-size:1.55rem!important; padding:.1rem 0 .25rem!important;}
[data-testid="stHeading"] h3 {font-size:1.05rem!important; padding:.15rem 0!important;}
[data-testid="stCaptionContainer"] {margin-bottom:0!important;}
[data-testid="stCaptionContainer"] p {font-size:.77rem; margin-bottom:.2rem;}
[data-testid="stTooltipIcon"] {position:relative;}
[data-testid="stTooltipIcon"] svg {opacity:0;}
[data-testid="stTooltipIcon"]::before {content:"?"; display:inline-flex; align-items:center;
 justify-content:center; width:15px; height:15px; border:1px solid currentColor;
 border-radius:50%; font:700 11px/1 sans-serif; position:absolute; inset:0;
 pointer-events:none;}
.st-key-resultados_contenido > [data-testid="stVerticalBlock"] {gap:1rem;}
.st-key-resultados_contenido [data-testid="stHeading"] {box-sizing:border-box;min-height:2.3rem;padding-bottom:.45rem;}
.st-key-resultados_contenido [data-testid="stHeading"] h3 {line-height:1.35;padding:0!important;}
.st-key-resultados_contenido [data-testid="stImage"] {padding-top:.35rem;}
.st-key-resultados_contenido [data-testid="stMetricLabel"] p {white-space:normal;}
.st-key-resultados_contenido [data-testid="stMetricLabel"] {
 display:flex;align-items:flex-start;justify-content:flex-start;gap:.3rem;
 min-height:2.4em;}
.st-key-resultados_contenido [data-testid="stMetric"] {
 padding:.55rem .7rem;box-sizing:border-box;height:100%;}
.st-key-resultados_contenido [data-testid="stMetric"] > div {padding:0;}
.st-key-resultados_contenido [data-testid="stMetricValue"] {padding:0;font-variant-numeric:tabular-nums;}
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
    rate = round(1000/config.symbol_period_ns)
    st.session_state['case_rate'] = rate if rate in CASE_RATES else 4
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


def load_selected(folder):
    try:
        source, config = load_experiment(folder)
        if config.channel not in PANEL_CHANNELS:
            st.session_state['notice'] = (
                'warning','El canal de esta simulación está archivado. Puedes consultar sus resultados '
                'y exportar su configuración desde el historial.')
            return
        evaluation_file = folder/'evaluacion.json'
        trials = json.loads(evaluation_file.read_text(encoding='utf-8'))['trials'] if evaluation_file.exists() else 1
        settings = config.to_dict()
        if settings['equalizer'] not in PANEL_EQUALIZERS or settings['decoder_decision']!='hard':
            if settings['equalizer'] not in PANEL_EQUALIZERS:
                settings.update(equalizer='ls',decision_directed=False)
            settings['decoder_decision'] = 'hard'
        settings.update(PANEL_PROFILE_SETTINGS.get(settings['channel'], {}))
        if settings['channel'] in CASE_OPERATING_CONDITIONS:
            settings['legacy_case_model'] = False
        if settings != config.to_dict():
            config = LinkConfig.from_dict(settings)
            st.session_state['notice'] = ('warning','Se han adaptado los parámetros recuperados al panel del proyecto. '
                                          'Los resultados guardados corresponden a la configuración original.')
        set_defaults(config)
        st.session_state.update(trials=trials, loaded_source=source, src_kind=SOURCE_FROM_TRIAL,
                                section=SETUP)
    except (OSError,ValueError,KeyError,TypeError) as error:
        st.session_state['notice'] = ('error',str(error))


def open_results(folder):
    st.session_state.update(selected_simulation=folder, result_folder=folder, section=RESULTS_TAB)


def open_clicked_row(table_key, folders):
    selection = st.session_state[table_key]['selection']
    if selection['cells']:
        row, _column = selection['cells'][0]
        st.session_state[table_key] = {'selection':{**selection,'cells':[]}}
        if 0<=row<len(folders):
            open_results(folders[row])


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
             'direct':'Compensación sin cancelar ecos',
             'ls':'LS con pilotos','lms':'LMS','dfe':'DFE con pilotos',
             'ridge':'MAP con previa gaussiana','estimated_mmse':'MMSE · canal estimado',
             'wiener_oracle':'Wiener · referencia ideal','visualize':'Visualizar errores',
             'reliable':'CRC y retransmisiones'}
    if field=='channel_estimator':
        names['ls'] = 'Mínimos cuadrados (LS)'
    elif field=='channel':
        names = CHANNEL_LABELS
    return st.selectbox(label,options,index=options.index(defaults[field]) if defaults[field] in options else 0,
                        format_func=lambda value:names.get(value,value),key='cfg_'+field,help=FIELD_HELP[field],disabled=disabled)


def integer(label,field,minimum,maximum,disabled=False):
    return int(st.number_input(label,min_value=minimum,max_value=maximum,
                               value=defaults[field],step=1,key='cfg_'+field,help=FIELD_HELP[field],disabled=disabled))


if folder := st.session_state.pop('completed_folder', None):
    open_results(folder)
setup,results_tab,history,help_tab = st.tabs(
    [SETUP,RESULTS_TAB,HISTORY,GUIDE], key='section', on_change='rerun')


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
    operating = CASE_OPERATING_CONDITIONS.get(st.session_state.get('cfg_channel',defaults['channel']))
    lane('Transmisor →')
    source_col, packet_col, compression_col, code_col, interleave_col, modulation_col, pilot_col = st.columns(
        [1.70, .83, 1.12, 1.27, .86, 1, 1], gap='small')
    with source_col:
        block('T1 Fuente de información')
        choices = ['Texto','Quijote de prueba','Imagen de ejemplo','Telemetría de ejemplo','Cargar imagen']
        if 'loaded_source' in st.session_state:
            choices.insert(0,SOURCE_FROM_TRIAL)
        if operating:
            source_choice = operating[4]
            st.caption('Fuente',help=UI_HELP['source'])
            st.markdown(source_choice)
        else:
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
    scenario,coeff,off,noise,snr,propagation = st.columns([1.62,1.42,1.05,.75,1,1.6], gap='small')
    with scenario:
        cfg['channel'] = select('Escenario','channel',PANEL_CHANNELS)
    public_taps = cfg['channel'].startswith('known_')
    cfg['symbol_period_ns'] = LinkConfig.symbol_period_ns
    cfg.update(PANEL_PROFILE_SETTINGS.get(cfg['channel'], {}))
    with coeff:
        taps = st.text_input('Taps [I,Q]',json.dumps(defaults['taps']),key='cfg_taps',
                             help=FIELD_HELP['taps'],disabled=not public_taps)
    with off:
        if operating:
            st.caption('Offset [I,Q]',help=FIELD_HELP['offset'])
            st.markdown('[0, 0]')
            offset = '[0, 0]'
        else:
            offset = st.text_input('Offset [I,Q]',json.dumps(defaults['offset']),key='cfg_offset',help=FIELD_HELP['offset'])
    with noise:
        if operating:
            cfg['noise_enabled'] = True
            st.caption('Ruido',help=FIELD_HELP['noise_enabled'])
            st.markdown('Activado')
        else:
            cfg['noise_enabled'] = st.checkbox('Añadir ruido',value=defaults['noise_enabled'],
                                               key='cfg_noise_enabled',help=FIELD_HELP['noise_enabled'])
    with snr:
        if operating:
            cfg['esn0_db'] = operating[1]
            st.caption('Es/N₀ efectivo',help=FIELD_HELP['esn0_db'])
            esn0 = st.empty()
        else:
            cfg['esn0_db'] = decimal('Es/N0 (dB)','esn0_db',-20.,80.,.5,disabled=not cfg['noise_enabled'])
    with propagation:
        if operating:
            rate = st.selectbox('Velocidad de símbolo',CASE_RATES,index=CASE_RATES.index(round(1000/operating[0])),
                                format_func=lambda value:f'{value} Msímbolos/s',
                                key='case_rate',help=FIELD_HELP['symbol_period_ns'])
            cfg['symbol_period_ns'] = 1000/rate
            effective = effective_esn0_db(LinkConfig(channel=cfg['channel'],esn0_db=cfg['esn0_db'],
                                                     symbol_period_ns=cfg['symbol_period_ns']))
            esn0.markdown(f'{effective:.2f} dB')
            st.caption(f'Referencia: {operating[1]:g} dB a {1000/operating[0]:g} Msímbolos/s')
        else:
            st.caption('Velocidad de símbolo',help=FIELD_HELP['symbol_period_ns'])
            st.markdown(f"{1000/cfg['symbol_period_ns']:g} Msímbolos/s · {cfg['symbol_period_ns']:g} ns")

    lane('Receptor →')
    estimation_col,eq_col,demod_col,decoding_col,end_col = st.columns([1.35,1.5,1.12,1.12,1.12], gap='small')
    with estimation_col:
        block('R1 Separación de pilotos y datos',fixed=True)
        estimator_title = 'R2 Estimación del canal'
        if st.session_state.get('cfg_equalizer',defaults['equalizer'])=='dfe':
            estimator_title += ' (diagnóstico)'
        block(estimator_title)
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
        block('R3 Ecualización')
        fixed_public = not cfg['channel'].startswith('hidden')
        equalizers = PANEL_EQUALIZERS if fixed_public else PANEL_EQUALIZERS[:-1]
        if st.session_state.get('cfg_equalizer',defaults['equalizer']) not in equalizers:
            st.session_state['cfg_equalizer'] = 'ls'
        cfg['equalizer'] = select('Ecualizador','equalizer',equalizers)
        adaptive = cfg['equalizer']=='lms'
        length,delay,step = st.columns(3,gap='small')
        with length:
            cfg['equalizer_length'] = integer('Longitud M','equalizer_length',1,64)
        with delay:
            cfg['delay'] = integer('Retardo D','delay',0,63)
        with step:
            cfg['step'] = decimal('Paso LMS','step',.00001,1.99,.01,'%.5f',disabled=not adaptive)
        if not adaptive:
            st.session_state['cfg_decision_directed'] = False
        tracking,feedback = st.columns([1.3,1],gap='small',vertical_alignment='bottom')
        cfg['decision_directed'] = tracking.checkbox('Seguir en datos',value=defaults['decision_directed'],
            key='cfg_decision_directed',help=FIELD_HELP['decision_directed'],disabled=not adaptive)
        with feedback:
            cfg['dfe_feedback_length'] = integer('Taps DFE','dfe_feedback_length',1,16,
                                                 disabled=cfg['equalizer']!='dfe')
    with demod_col:
        block('R4 Demodulación',fixed=True)
    cfg['decoder_decision'] = 'hard'
    convolutional = cfg['coding']=='convolutional'
    with decoding_col:
        block('R5 Desaleatorización',fixed=True)
        block('R6 Desentrelazado',fixed=True)
        block('R7 Decodificación de canal')
        cfg['decision_depth'] = integer('Profundidad Viterbi','decision_depth',1,128,disabled=not convolutional)
    with end_col:
        for title in ('R8 Verificación de integridad','R9 Lectura de cabecera','R10 Decodificación de fuente',
                      'R11 Reensamblado','R12 Destino de información'):
            block(title,fixed=True)

    delivery_panel, series_panel = st.columns([1,1.13],gap='small')
    with delivery_panel:
        lane('Control de entrega y retransmisiones')
        mode,retries,feedback,wait = st.columns([1.65,1,1,1],
                                                        vertical_alignment='bottom',gap='small')
        with mode:
            if operating:
                cfg['delivery_mode'] = 'reliable'
                st.caption('Modo de entrega',help=FIELD_HELP['delivery_mode'])
                st.markdown('CRC y retransmisiones')
            else:
                cfg['delivery_mode'] = select('Modo de entrega','delivery_mode',['visualize','reliable'])
        arq = cfg['delivery_mode']=='reliable'
        if operating:
            cfg['max_retransmissions'] = 3
            cfg['feedback_symbols'] = round(operating[2] / cfg['symbol_period_ns'])
            cfg['turnaround_symbols'] = round(operating[3] / cfg['symbol_period_ns'])
        with retries:
            if operating:
                st.caption('Reenvíos máx.',help=FIELD_HELP['max_retransmissions'])
                st.markdown('3')
            else:
                cfg['max_retransmissions'] = integer('Reenvíos máx.','max_retransmissions',0,10,disabled=not arq)
        with feedback:
            if operating:
                st.caption('ACK/NACK',help=FIELD_HELP['feedback_symbols'])
                st.markdown(f'{operating[2]/1e6:g} ms')
            else:
                cfg['feedback_symbols'] = integer('ACK/NACK (símbolos)','feedback_symbols',1,4096,disabled=not arq)
        with wait:
            if operating:
                st.caption('Espera',help=FIELD_HELP['turnaround_symbols'])
                st.markdown(f'{operating[3]/1e6:g} ms')
            else:
                cfg['turnaround_symbols'] = integer('Espera (símbolos)','turnaround_symbols',0,4096,disabled=not arq)

    with series_panel:
        lane('Simulación')
        seed,count,name,run = st.columns([1.15,.85,2.1,1],vertical_alignment='bottom',gap='small')
        with seed:
            cfg['seed'] = integer('Semilla inicial','seed',0,2**32-1)
        with count:
            trials = st.number_input('Repeticiones',1,20,RUN_DEFAULTS['trials'],key='trials',help=UI_HELP['trials'])
        with name:
            label = st.text_input('Nombre de la simulación', key='simulation_name', max_chars=100,
                                  placeholder='Ej.: imagen, canal fijo', help=UI_HELP['label'])
        with run:
            submitted = st.button('Simular', type='primary', width='stretch',key='run',
                                  help=UI_HELP['run'])
        st.html('<p class="tdi-run-note">Con semilla 101 y tres repeticiones se ejecutan 101, 102 y 103.</p>')
    if submitted:
        try:
            if not label.strip():
                raise ValueError('Escribe un nombre para la simulación.')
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
            elif source_choice in ('Quijote de prueba','Telemetría de ejemplo'):
                filename = {'Quijote de prueba':'quijote_prueba.txt',
                            'Telemetría de ejemplo':'telemetria_prueba.csv'}[source_choice]
                data = text_source((ROOT/'datos/proyecto_final'/filename).read_bytes().decode('utf-8'))
            else:
                if uploaded is None:
                    raise ValueError('Selecciona una imagen')
                with Image.open(uploaded) as image:
                    data = image_source(image)
            with st.spinner('Simulando y guardando los resultados…'):
                if trials == 1:
                    result = simulate(data,configuration)
                    series = None
                else:
                    series = simulate_series(data,configuration,None,int(trials))
                    result = series[2][0]
                folder = save_experiment(result,RESULTS,label.strip(),series=series)
            st.session_state['completed_folder'] = folder
            st.rerun()
        except (ValueError,TypeError,OSError,np.linalg.LinAlgError) as error:
            st.error(str(error))


def simulation_label(folder):
    try:
        meta = json.loads((folder/'experimento.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return folder.name
    label = meta.get('label',folder.name)
    if str(label).startswith('evaluacion_evaluacion_'):
        label = 'Repetición de una serie anterior'
    try:
        date = datetime.fromisoformat(meta['saved_at']).strftime('%d/%m/%Y %H:%M:%S')
    except (KeyError,TypeError,ValueError):
        date = folder.name[:15]
    identifier = folder.name.rsplit('_',1)[-1]
    runs = meta.get('runs',1)
    suffix = f' · {runs} semillas' if isinstance(runs,int) and runs>1 else ''
    return f'{label}{suffix} · {date} · {identifier}'


def show_metrics(metrics, runs):
    st.subheader('Métricas de transmisión',anchor=False)
    if len(runs)>1:
        counts = f"BER sobre {metrics['bits_after_fec']:,} bits de trama · PER sobre {metrics['packets']:,} paquetes"
        st.caption(f"Conjunto de {len(runs)} semillas · "+counts.replace(',', ' '))
        exact = f"{sum(run['exact_reconstruction'] for run in runs)} de {len(runs)}"
    else:
        exact = 'Sí' if metrics['exact_reconstruction'] else 'No'
    labels = (
        ('BER tras FEC',f"{metrics['ber_after_fec']:.3g}",'ber'),
        ('Paquetes incorrectos',f"{100*metrics['packet_error_rate']:.1f} %",'per'),
        ('Bits útiles',f"{metrics['useful_bits']:,}".replace(',', ' '),'useful_bits'),
        ('Símbolos totales',f"{metrics['channel_uses']:,}".replace(',', ' '),'uses'),
        ('Tasa bruta (Mbit/s)',f"{metrics['gross_bitrate_mbps']:.3f}",'gross_bitrate'),
        ('Tasa útil (Mbit/s)',f"{metrics['goodput_mbps']:.3f}",'goodput'),
        ('Retransmisiones',metrics['retransmissions'],'retries'),
        ('Fallos de CRC',metrics['crc_failed_attempts'],'crc'),
        ('Latencia media (ms)',f"{metrics['mean_packet_latency_ms']:.3f}",'latency'),
        ('Transferencia media (ms)',f"{metrics['transfer_duration_ms']/len(runs):.3f}",'transfer_duration'),
        ('Reconstrucción exacta',exact,'exact'),
    )
    with st.grid(columns='auto',min_column_width=175,gap='small'):
        for label,value,help_key in labels:
            st.metric(label,value,help=UI_HELP[help_key],border=True)


def show_case_requirements(config, runs):
    checks = case_requirement_checks(config.channel,runs)
    if not checks:
        return
    st.subheader('Requisitos del caso',anchor=False,help=UI_HELP['case_requirements'])
    operating = CASE_OPERATING_CONDITIONS[config.channel]
    source_bytes = {'Quijote de prueba':5056,'Imagen de ejemplo':12288,'Telemetría de ejemplo':1668}[operating[4]]
    comparable = (not config.legacy_case_model and config.noise_enabled and config.esn0_db==operating[1]
                  and config.offset==(0.,0.) and config.delivery_mode=='reliable' and config.max_retransmissions==3
                  and np.isclose(config.feedback_symbols*config.symbol_period_ns,operating[2])
                  and np.isclose(config.turnaround_symbols*config.symbol_period_ns,operating[3])
                  and all(run['source_bytes']==source_bytes for run in runs))
    if not comparable:
        st.caption('Esta simulación tiene condiciones de operación distintas de las vigentes. '
                   'Volved a simular en el escenario del caso para comprobar los requisitos.')
    st.dataframe([{
        'Métrica':label,'Resultado':f'{value*scale:.4g} {unit}' if value is not None else 'Sin datos',
        'Límite':f'{relation} {limit*scale:g} {unit}',
        'Cumple':('Sí' if passed else 'No') if comparable and passed is not None else '—',
    } for label,value,limit,relation,scale,unit,passed in checks],hide_index=True)


def show_plot_row(folder, title, filenames, help_keys, widths):
    help_text = '\n\n'.join(UI_HELP[key] for key in help_keys)
    st.subheader(title,anchor=False,help=help_text)
    for column,filename in zip(st.columns(widths,gap='medium'),filenames):
        column.image(str(folder/f'{filename}.png'),width='stretch')


def show_series(folder,runs,metrics):
    save_series_plots(folder,runs,metrics['ber_after_fec'])
    st.caption('Para consultar constelaciones, entrenamiento o reconstrucción, elige una semilla.')
    show_plot_row(folder,'BER, error de paquete y coste por semilla',
                  ('ber_semillas','per_semillas','coste_semillas'),
                  ('series_ber','packet_errors_plot','cost_plot'),[1,1,1])

    st.subheader('Desglose por semilla',anchor=False)
    rows = [{'Semilla':seed,'Errores tras FEC':m['errors_after_fec'],'Bits tras FEC':m['bits_after_fec'],
             'BER tras FEC':m['ber_after_fec'],'PER (%)':100*m['packet_error_rate'],
             'PER primer intento (%)':100*m['first_attempt_packet_error_rate'] if 'first_attempt_packet_error_rate' in m else None,
             'Bits de trama / fuente (%)':100*m['first_frame_bit_ratio'] if 'first_frame_bit_ratio' in m else None,
             'Paquetes fuera de 2 ms o perdidos':m.get('late_or_lost_packets'),
             'Bits útiles':m['useful_bits'],'Símbolos totales':m['channel_uses'],
             'Tasa bruta (Mbit/s)':m['gross_bitrate_mbps'],
             'Tasa útil (Mbit/s)':m['goodput_mbps'],
             'Latencia media (ms)':m['mean_packet_latency_ms'],
             'Transferencia (ms)':m['transfer_duration_ms'],
             'Reconstrucción exacta':'Sí' if m['exact_reconstruction'] else 'No'} for seed,m in runs.items()]
    st.dataframe(rows,hide_index=True,column_config={
        'BER tras FEC':st.column_config.NumberColumn(format='%.4g'),
        'PER (%)':st.column_config.NumberColumn(format='%.2f'),
        **{key:st.column_config.NumberColumn(format='%.4f') for key in (
            'Tasa bruta (Mbit/s)','Tasa útil (Mbit/s)','Latencia media (ms)','Transferencia (ms)')},
    })
    data = StringIO()
    writer = csv.DictWriter(data,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
    st.download_button('Descargar CSV por semilla',data.getvalue().encode('utf-8-sig'),
                       file_name='semillas.csv',mime='text/csv')
    with st.expander('Medias y dispersión entre semillas'):
        summary = []
        for label in ('BER tras FEC','PER (%)','Tasa bruta (Mbit/s)','Tasa útil (Mbit/s)',
                      'Latencia media (ms)','Transferencia (ms)'):
            values = np.array([row[label] for row in rows])
            summary.append({'Métrica':label,'Media':f'{values.mean():.4g}',
                            'Desviación típica':f'{values.std(ddof=1):.4g}',
                            'Mínimo':f'{values.min():.4g}','Máximo':f'{values.max():.4g}'})
        st.caption('Cada semilla pesa lo mismo en estas medias. Las métricas conjuntas ponderan por su denominador.')
        st.dataframe(summary,hide_index=True)


def show_run(source,cfg,run_folder,seed,metrics):
    save_run_plots(run_folder,seed,metrics)
    st.subheader('Reconstrucción',anchor=False,help=UI_HELP['reconstruction'])
    original, received = st.columns(2)
    if source.kind=='text':
        original.text_area('Original',source.data.decode('utf-8',errors='replace'),
                           height=170,disabled=True,help=UI_HELP['text'])
        received.text_area('Recibido', (run_folder/'recibido.txt').read_text(encoding='utf-8'),
                           height=170,disabled=True,help=UI_HELP['text'])
    elif source.kind=='image':
        original.image(str(run_folder/'original.png'),caption='Original',width=260)
        received.image(str(run_folder/'recibida.png'),caption='Recibida · gris en bloques no entregados',width=260)
    st.caption(f"Bytes entregados: {metrics['valid_bytes']} / {metrics['source_bytes']}. "
               f"Paquetes sin entregar por límite: {metrics.get('exhausted_packets',0)}.")
    if metrics.get('diverged_chunks',0):
        st.warning('Hay entrenamientos divergentes. Revisa los parámetros del receptor.')

    for title,filenames,help_keys in (
        ('Constelación y distribución de amplitud',('constelacion','amplitud'),
         ('constellation_plot','amplitude_plot')),
        ('Errores y aprendizaje',('errores','ber_etapas'),('learning_plot','ber_by_stage')),
        ('Entrega, coste y error de paquete',('entrega','per_intentos'),
         ('delivery_plot','packet_errors_plot')),
    ):
        if (run_folder/f'{filenames[0]}.png').is_file():
            show_plot_row(run_folder,title,filenames,help_keys,[2,1])

    if (run_folder/'imagen.png').is_file():
        st.subheader('Imagen y diferencia',anchor=False,help=UI_HELP['image_difference'])
        st.image(str(run_folder/'imagen.png'),width='stretch')

    st.subheader('Canal estimado',anchor=False,help=UI_HELP['channel_plot'])
    last = None
    failed = 0
    training = run_folder/'entrenamiento.csv'
    if training.is_file():
        with training.open(encoding='utf-8-sig',newline='') as stream:
            for row in csv.DictReader(stream):
                if row.get('channel_estimation_failed')=='True':
                    failed += 1
                else:
                    last = row
    if failed:
        st.caption(f'R2 no obtuvo una estimación en {failed} fragmento(s). El DFE siguió funcionando.')
    taps = [{'Tap':i,'I':float(last[f'estimated_h{i}_i']),'Q':float(last[f'estimated_h{i}_q'])}
            for i in range(cfg.channel_memory) if last and last.get(f'estimated_h{i}_i')]
    if taps:
        st.dataframe(taps,hide_index=True,width=520)
    else:
        st.caption('Esta ejecución no contiene coeficientes del canal estimado.')
    metadata_path = run_folder/'canal.json'
    if metadata_path.is_file():
        meta = json.loads(metadata_path.read_text(encoding='utf-8'))
        if meta.get('paths'):
            st.caption(f"Perfil {meta['profile']}. Adaptación discreta de una tabla publicada.")
            st.link_button('Fuente del perfil',meta['source'])


def show_results(folder,controls):
    source,cfg = load_experiment(folder)
    paths = saved_runs(folder,cfg.seed)
    view,config = controls
    seed = cfg.seed
    if len(paths)>1:
        scope_choice = view.selectbox('Alcance de los resultados',['Todas las semillas',*paths],
                                      format_func=lambda value:f'Semilla {value}' if isinstance(value,int) else value,
                                      key=f'seed_{folder.name}',help=UI_HELP['result_seed'])
        seed = scope_choice if isinstance(scope_choice,int) else None
    with config.popover('Ver configuración'):
        excluded_fields = INTERNAL_CONFIG_FIELDS
        if cfg.channel.startswith('hidden'):
            excluded_fields = excluded_fields | {'taps','doppler_hz'}
        settings = {key:value for key,value in cfg.to_dict().items() if key not in excluded_fields}
        settings['channel'] = CHANNEL_LABELS[cfg.channel]
        if cfg.equalizer not in PANEL_EQUALIZERS or cfg.decoder_decision!='hard':
            st.caption('Esta simulación histórica utilizó ajustes de recepción de una versión anterior. '
                       'Los ajustes originales están en el JSON exportado.')
            if cfg.equalizer not in PANEL_EQUALIZERS:
                settings.pop('equalizer')
        st.json(settings)

    channel_level = f'Es/N₀ = {effective_esn0_db(cfg):.2f} dB' if cfg.noise_enabled else 'ruido desactivado'
    scope = f'{len(paths)} semillas' if seed is None else f'Semilla {seed}'
    st.caption(f'{scope} · {source.name} · {len(source.data)} bytes · {cfg.modulation} · '
               f'{cfg.coding} · {CHANNEL_LABELS[cfg.channel]} · {1000/cfg.symbol_period_ns:g} Msímbolos/s · {channel_level}')
    with st.container(key='resultados_contenido'):
        if seed is None:
            runs = {value:run_metrics(path) for value,path in paths.items()}
            totals = aggregate_metrics(list(runs.values()))
            show_metrics(totals,list(runs.values()))
            show_case_requirements(cfg,list(runs.values()))
            show_series(folder,runs,totals)
        else:
            folder = paths[seed]
            metrics = run_metrics(folder)
            show_metrics(metrics,[metrics])
            show_case_requirements(cfg,[metrics])
            show_run(source,cfg,folder,seed,metrics)


def remove_simulations(folders):
    removed = []
    errors = []
    for folder in folders:
        try:
            removed.append(trash_experiment(RESULTS,folder))
        except (OSError,ValueError) as error:
            errors.append(f'{folder.name}: {error}')
    if removed:
        st.session_state['last_removed'] = removed
        st.session_state['notice'] = ('success',f'Simulaciones movidas a la papelera: {len(removed)}.')
    if errors:
        st.session_state['notice'] = ('error',' · '.join(errors))


def undo_delete():
    pending = []
    for removed, original in st.session_state.pop('last_removed', []):
        try:
            if original.exists():
                raise ValueError('Ya existe una carpeta con el mismo nombre')
            removed.rename(original)
        except (OSError, ValueError):
            pending.append((removed, original))
    if pending:
        st.session_state['last_removed'] = pending
        st.session_state['notice'] = ('error','No se han podido restaurar todas las simulaciones.')
    else:
        st.session_state['notice'] = ('success','Simulaciones restauradas.')


if results_tab.open or history.open:
    inaccessible = []
    try:
        saved = list_experiments(RESULTS,on_permission_error=inaccessible.append)
    except OSError as error:
        saved = []
        st.error(f'No se puede leer la carpeta de simulaciones. {error}')
    if inaccessible:
        st.warning(f'Simulaciones que no se han podido listar por falta de permisos de lectura: {len(inaccessible)}.')
    names = {path:simulation_label(path) for path in saved}

notice = st.session_state.pop('notice', None)
if notice:
    getattr(st,notice[0])(notice[1])

if results_tab.open:
    with results_tab:
        if not saved:
            st.info('Pon un nombre y pulsa Simular en Configuración del sistema.')
        else:
            if st.session_state.get('result_folder') not in saved:
                selected = st.session_state.get('selected_simulation')
                st.session_state['result_folder'] = selected if selected in saved else saved[0]
            selector,view,config,_space = st.columns([5,2.4,2,3],vertical_alignment='bottom')
            current = selector.selectbox('Simulación',saved,format_func=names.get,key='result_folder',
                                         help=UI_HELP['saved'])
            st.session_state['selected_simulation'] = current
            try:
                show_results(current,(view,config))
            except (OSError,ValueError,TypeError,KeyError) as error:
                st.error(f'No se pueden abrir estos resultados. {error}')

if history.open:
    with history:
        if not saved:
            st.info('Las simulaciones aparecen aquí al pulsar Simular.')
        else:
            records = [{'Simulación':names[path]} for path in saved]
            # Cambia la identidad al cambiar las filas para descartar selecciones por índice obsoletas.
            table_key = f'history_{hash(tuple(saved))}'
            st.caption('Pulsa el nombre para abrir los resultados. Usa las casillas para seleccionar simulaciones.')
            table = st.dataframe(records,hide_index=True,selection_mode=['multi-row','single-cell'],
                                 on_select=lambda:open_clicked_row(table_key,saved),key=table_key,height=380)
            marked = [saved[i] for i in table.selection.rows if i<len(saved)]
            view,load,export,remove = st.columns(4)
            single = marked[0] if len(marked)==1 else None
            view.button('Ver resultados',on_click=open_results,args=(single,),disabled=single is None)
            load.button('Cargar fuente y configuración',on_click=load_selected,args=(single,),
                        disabled=single is None)
            export.download_button('Descargar ZIP',lambda:export_results_zip(marked),
                                   file_name=f'{single.name}.zip' if single else 'simulaciones.zip',
                                   mime='application/zip',disabled=not marked,on_click='ignore',
                                   help='Exporta las gráficas y el JSON de cada simulación marcada.')
            remove.button('Eliminar seleccionadas',on_click=remove_simulations,args=(marked,),
                          disabled=not marked)
        if 'last_removed' in st.session_state:
            st.button('Deshacer eliminación',on_click=undo_delete)

if help_tab.open:
    with help_tab:
        manual = (ROOT/'docs/manual_proyecto_final.html').read_text(encoding='utf-8')
        st.html(manual[manual.index('<style>'):manual.index('</main>')+len('</main>')])
