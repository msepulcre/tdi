"""Panel apaisado: python -m streamlit run app_proyecto_final.py"""
import csv
from datetime import datetime
from html import escape
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import zipfile
import altair as alt
import numpy as np
from PIL import Image
import streamlit as st
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import demo_text,demo_image,text_source,image_source
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import (save_experiment,load_experiment,list_experiments,
                                         trash_experiment)
from tdi.final_project.evaluation import simulate_series
from tdi.final_project.help_text import FIELD_HELP,UI_HELP
from tdi.final_project.result_views import aggregate_metrics,run_metrics,saved_runs

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get('TDI_RESULTS_DIR', ROOT/'resultados/proyecto_final')).resolve()
SOURCE_FROM_TRIAL = 'Fuente de la simulación cargada'
RUN_DEFAULTS = {'trials':1, 'simulation_name':''}
SETUP = 'Configuración del sistema'
RESULTS_TAB = 'Resultados'
HISTORY = 'Simulaciones realizadas'
GUIDE = 'Guía'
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
.st-key-resultados_contenido [data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;}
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


def load_selected(folder):
    try:
        source, config = load_experiment(folder)
        evaluation_file = folder/'evaluacion.json'
        trials = json.loads(evaluation_file.read_text(encoding='utf-8'))['trials'] if evaluation_file.exists() else 1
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
            elif source_choice=='Telemetría de ejemplo':
                data = text_source((ROOT/'datos/proyecto_final/telemetria_prueba.csv').read_text(encoding='utf-8'))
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
        ('Bits útiles por símbolo',f"{metrics['goodput_exact_blocks_bits_per_use']:.3f}",'goodput'),
        ('Retransmisiones',metrics['retransmissions'],'retries'),
        ('Fallos de CRC',metrics['crc_failed_attempts'],'crc'),
        ('Latencia (símbolos)',f"{metrics['mean_packet_latency_symbols']:.0f}",'latency'),
        ('Reconstrucción exacta',exact,'exact'),
    )
    with st.grid(columns='auto',min_column_width=130,gap='small'):
        for label,value,help_key in labels:
            st.metric(label,value,help=UI_HELP[help_key])


def show_ber(rows, combined=None):
    ymax = min(1,max(.001,1.08*max(row['BER'] for row in rows)))
    points = alt.Chart(alt.Data(values=rows)).mark_point(filled=True,size=85).encode(
        x=alt.X('Semilla:N',sort=None,axis=alt.Axis(labelAngle=0)),
        y=alt.Y('BER:Q',title='Fracción de bits',scale=alt.Scale(domain=[0,ymax]),
                axis=alt.Axis(format='.2~g',tickCount=4)),
        color=alt.Color('Etapa:N',legend=alt.Legend(orient='bottom',title=None)),
        xOffset=alt.XOffset('Etapa:N',sort=['Antes de FEC','Después de FEC']),
        tooltip=['Semilla:N','Etapa:N',alt.Tooltip('BER:Q',format='.4g'),
                 'Errores:Q','Bits comparados:Q'],
    )
    if combined is not None:
        line = alt.Chart(alt.Data(values=[{'BER':combined}])).mark_rule(
            strokeDash=[6,4],color='#415a70').encode(y='BER:Q')
        points = points+line
    st.altair_chart(points.properties(height=245),width='stretch')


def ber_rows(runs):
    return [{'Semilla':str(seed),'Etapa':label,'BER':metrics[f'ber_{stage}_fec'],
             'Errores':metrics[f'errors_{stage}_fec'],'Bits comparados':metrics[f'bits_{stage}_fec']}
            for seed,metrics in runs.items()
            for stage,label in (('before','Antes de FEC'),('after','Después de FEC'))]


def show_packet_errors(runs):
    rows = [{'Semilla':str(seed),'Momento':label,'PER':metrics[key]/metrics['packets']}
            for seed,metrics in runs.items()
            for label,key in (('Primer intento','first_attempt_incorrect'),('Al finalizar','incorrect_packets'))]
    bars = alt.Chart(alt.Data(values=rows)).encode(
        x=alt.X('Semilla:N',sort=None,axis=alt.Axis(labelAngle=0)),
        y=alt.Y('PER:Q',axis=alt.Axis(format='%'),scale=alt.Scale(domain=[0,1])),
        xOffset=alt.XOffset('Momento:N',sort=['Primer intento','Al finalizar']),
        color=alt.Color('Momento:N',legend=alt.Legend(orient='bottom',title=None)),
        tooltip=['Semilla:N','Momento:N',alt.Tooltip('PER:Q',format='.1%')],
    )
    chart = bars.mark_bar()+bars.mark_tick(size=12,thickness=2)
    st.altair_chart(chart.properties(height=245),width='stretch')


def show_resource_cost(runs):
    costs = (('Datos','data_symbols'),('Pilotos','pilot_symbols'),('Guardas','guard_symbols'),
             ('ACK/NACK','feedback_channel_uses'),('Espera','turnaround_channel_uses'))
    rows = [{'Semilla':str(seed),'Recurso':label,'Símbolos':metrics.get(key,0)}
            for seed,metrics in runs.items() for label,key in costs]
    chart = alt.Chart(alt.Data(values=rows)).mark_bar().encode(
        x=alt.X('Semilla:N',sort=None,axis=alt.Axis(labelAngle=0)),
        y=alt.Y('Símbolos:Q',title='Períodos de símbolo',stack='zero'),
        color=alt.Color('Recurso:N',legend=alt.Legend(orient='bottom',title=None)),
        tooltip=['Semilla:N','Recurso:N','Símbolos:Q'],
    )
    st.altair_chart(chart.properties(height=245),width='stretch')


def show_series(runs, metrics):
    st.caption('Para consultar constelaciones, entrenamiento o reconstrucción, elige una semilla.')
    ber, packets, cost = st.columns(3)
    with ber:
        st.subheader('BER por semilla',anchor=False,help=UI_HELP['series_ber'])
        show_ber(ber_rows(runs),metrics['ber_after_fec'])
    with packets:
        st.subheader('Error de paquete',anchor=False,help=UI_HELP['packet_errors_plot'])
        show_packet_errors(runs)
    with cost:
        st.subheader('Coste de transmisión',anchor=False,help=UI_HELP['cost_plot'])
        show_resource_cost(runs)

    st.subheader('Desglose por semilla',anchor=False)
    rows = [{'Semilla':seed,'Errores tras FEC':m['errors_after_fec'],'Bits tras FEC':m['bits_after_fec'],
             'BER tras FEC':m['ber_after_fec'],'PER (%)':100*m['packet_error_rate'],
             'Bits útiles':m['useful_bits'],'Símbolos totales':m['channel_uses'],
             'Bits útiles por símbolo':m['goodput_exact_blocks_bits_per_use'],
             'Latencia (símbolos)':m['mean_packet_latency_symbols'],
             'Reconstrucción exacta':'Sí' if m['exact_reconstruction'] else 'No'} for seed,m in runs.items()]
    st.dataframe(rows,hide_index=True,column_config={
        'BER tras FEC':st.column_config.NumberColumn(format='%.4g'),
        'PER (%)':st.column_config.NumberColumn(format='%.2f'),
        'Bits útiles por símbolo':st.column_config.NumberColumn(format='%.4f'),
    })
    data = StringIO()
    writer = csv.DictWriter(data,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
    st.download_button('Descargar CSV por semilla',data.getvalue().encode('utf-8-sig'),
                       file_name='semillas.csv',mime='text/csv')
    with st.expander('Medias y dispersión entre semillas'):
        summary = []
        for label,key in (('BER tras FEC','BER tras FEC'),('PER (%)','PER (%)'),
                          ('Bits útiles por símbolo','Bits útiles por símbolo'),
                          ('Latencia media (símbolos)','Latencia (símbolos)')):
            values = np.array([row[key] for row in rows])
            summary.append({'Métrica':label,'Media':f'{values.mean():.4g}',
                            'Desviación típica':f'{values.std(ddof=1):.4g}',
                            'Mínimo':f'{values.min():.4g}','Máximo':f'{values.max():.4g}'})
        st.caption('Cada semilla pesa lo mismo en estas medias. Las métricas conjuntas ponderan por su denominador.')
        st.dataframe(summary,hide_index=True)


def show_amplitude(folder):
    samples = np.genfromtxt(folder/'constelacion.csv',delimiter=',',names=True,
                            encoding='utf-8-sig',ndmin=1)
    received = np.hypot(samples['rx_i'],samples['rx_q'])
    equalized = np.hypot(samples['eq_i'],samples['eq_q'])
    finite = np.isfinite(received)&np.isfinite(equalized)
    if not finite.any():
        st.caption('Esta ejecución no contiene muestras finitas de amplitud.')
        return
    received,equalized = received[finite],equalized[finite]
    limit = max(received.max(),equalized.max(),1)
    edges = np.linspace(0,limit,31)
    width = edges[1]-edges[0]
    rows = [{'Etapa':label,'Desde':float(left),'Hasta':float(right),'Densidad':int(count)/(len(values)*width)}
            for label,values in (('Antes de ecualizar',received),('Después de ecualizar',equalized))
            for left,right,count in zip(edges,edges[1:],np.histogram(values,bins=edges)[0])]
    chart = alt.Chart(alt.Data(values=rows)).mark_bar(opacity=.55).encode(
        x=alt.X('Desde:Q',bin='binned',title='Amplitud |I + jQ|'),
        x2='Hasta:Q',
        y=alt.Y('Densidad:Q',title='Densidad estimada',stack=None),
        color=alt.Color('Etapa:N',legend=alt.Legend(orient='bottom',title=None)),
        tooltip=['Etapa:N',alt.Tooltip('Desde:Q',format='.3f'),alt.Tooltip('Hasta:Q',format='.3f'),
                 alt.Tooltip('Densidad:Q',format='.3f')],
    )
    st.altair_chart(chart.properties(height=245),width='stretch')


def show_run(source,cfg,run_folder,seed,metrics):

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
    if metrics.get('diverged_chunks',0) or metrics.get('calibration_failed_chunks',0):
        st.warning('Hay entrenamientos divergentes o calibraciones inválidas. Revisa los parámetros del receptor.')

    for filename,title,help_key,side_title,side_help,side in (
        ('constelacion','Constelación','constellation_plot','Distribución de amplitud','amplitude_plot',
         lambda:show_amplitude(run_folder)),
        ('errores','Errores y aprendizaje','learning_plot','BER por etapa','ber_by_stage',
         lambda:show_ber(ber_rows({seed:metrics}))),
        ('entrega','Entrega y coste','delivery_plot','Error de paquete','packet_errors_plot',
         lambda:show_packet_errors({seed:metrics})),
    ):
        figure = run_folder/f'{filename}.png'
        if figure.is_file():
            main,detail = st.columns([2,1],gap='medium')
            with main:
                st.subheader(title,anchor=False,help=UI_HELP[help_key])
                st.image(str(figure),width='stretch')
            with detail:
                st.subheader(side_title,anchor=False,help=UI_HELP[side_help])
                side()

    if (run_folder/'imagen.png').is_file():
        st.subheader('Imagen y diferencia',anchor=False,help=UI_HELP['image_difference'])
        st.image(str(run_folder/'imagen.png'),width='stretch')

    st.subheader('Canal estimado',anchor=False,help=UI_HELP['channel_plot'])
    last = None
    training = run_folder/'entrenamiento.csv'
    if training.is_file():
        with training.open(encoding='utf-8-sig',newline='') as stream:
            for last in csv.DictReader(stream):
                pass
    taps = [{'Tap':i,'I':float(last[f'estimated_h{i}_i']),'Q':float(last[f'estimated_h{i}_q'])}
            for i in range(cfg.channel_memory) if last and f'estimated_h{i}_i' in last]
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
        st.json(cfg.to_dict())

    channel_level = f'Es/N₀ = {cfg.esn0_db:g} dB' if cfg.noise_enabled else 'ruido desactivado'
    scope = f'{len(paths)} semillas' if seed is None else f'Semilla {seed}'
    st.caption(f'{scope} · {source.name} · {len(source.data)} bytes · {cfg.modulation} · '
               f'{cfg.coding} · {cfg.channel} · {channel_level}')
    with st.container(key='resultados_contenido'):
        if seed is None:
            runs = {value:run_metrics(path) for value,path in paths.items()}
            totals = aggregate_metrics(list(runs.values()))
            show_metrics(totals,list(runs.values()))
            show_series(runs,totals)
        else:
            folder = paths[seed]
            metrics = run_metrics(folder)
            show_metrics(metrics,[metrics])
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


@st.fragment
def download_simulation(folder):
    if st.button('Preparar ZIP'):
        try:
            archive = BytesIO()
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zipped:
                for file in folder.rglob('*'):
                    if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(folder):
                        zipped.write(file,file.relative_to(folder))
            st.download_button('Descargar ZIP',archive.getvalue(),file_name=folder.name+'.zip')
        except OSError as error:
            st.error(str(error))


if results_tab.open or history.open:
    saved = list_experiments(RESULTS)
    names = {path:simulation_label(path) for path in saved}
    notice = st.session_state.pop('notice', None)
    if notice:
        (st.success if notice[0]=='success' else st.error)(notice[1])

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
            view,load,remove = st.columns(3)
            single = marked[0] if len(marked)==1 else None
            view.button('Ver resultados',on_click=open_results,args=(single,),disabled=single is None)
            load.button('Cargar fuente y configuración',on_click=load_selected,args=(single,),
                        disabled=single is None)
            remove.button('Eliminar seleccionadas',on_click=remove_simulations,args=(marked,),
                          disabled=not marked)
            if single:
                download_simulation(single)
        if 'last_removed' in st.session_state:
            st.button('Deshacer eliminación',on_click=undo_delete)

if help_tab.open:
    with help_tab:
        manual = (ROOT/'docs/manual_proyecto_final.html').read_text(encoding='utf-8')
        st.html(manual[manual.index('<style>'):manual.index('</main>')+len('</main>')])
