"""Panel apaisado: python -m streamlit run app_proyecto_final.py"""
from io import BytesIO
import json
import os
from pathlib import Path
import zipfile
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
st.markdown('''<style>
[data-testid="stMainBlockContainer"] {padding: 3.7rem 1.4rem 1rem;}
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
@media (max-width:1450px) {
 [data-testid="stMainBlockContainer"] {padding:3.7rem 1rem .5rem;}
 [data-testid="stWidgetLabel"] p {font-size:.8rem;}
 [data-testid="stVerticalBlock"] {gap:.3rem;}
}
</style>''',unsafe_allow_html=True)


def set_defaults(config):
    values = config.to_dict()
    st.session_state['defaults'] = values
    # Asignar desde el callback actualiza también los widgets del navegador;
    # borrar las claves permite que se restaure el valor viejo del formulario.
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


title,preset,apply = st.columns([2.5,2,1])
title.markdown('## Laboratorio TDI · enlace completo')
with preset:
    st.selectbox('Punto de partida',list(presets()),key='preset_choice',help=UI_HELP['preset'])
with apply:
    st.button('Aplicar punto de partida',on_click=apply_preset,width='stretch')
status = st.container()
defaults = {**LinkConfig().to_dict(),**st.session_state.get('defaults',{})}


def select(label,field,options):
    names = {'none':'Desactivado','huffman':'Huffman','arithmetic':'Aritmética','lz77':'LZ77',
             'hamming':'Hamming','secded':'Hamming extendido · SECDED','convolutional':'Convolucional',
             'known_flat':'Conocido · sin memoria','known_multipath':'Conocido · multitrayecto',
             'hidden_fixed':'Oculto · fijo','hidden_slow':'Oculto · cambio lento',
             'hidden_switch':'Oculto · cambio brusco','hidden_profile':'Oculto · perfil extendido',
             'profile_epa':'EPA · perfil publicado','profile_eva':'EVA · perfil publicado',
             'profile_eva_mobile':'EVA · Doppler aproximado','direct':'Calibrado, sin ecualización',
             'ls':'Ecualizador LS','lms':'LMS','nlms':'NLMS','hard':'Dura','soft':'Blanda · LLR',
             'ridge':'LS regularizado','estimated_mmse':'MMSE · canal estimado',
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
with setup:
    with st.form('transmission'):
        source_tab,tx_tab,channel_tab,rx_tab,delivery_tab = st.tabs(
            ['Fuente','Transmisor','Canal','Receptor','Entrega'])
        cfg = dict(defaults)
        with source_tab:
            left,right = st.columns([2,1])
            with left:
                choices = ['Texto','Imagen de ejemplo','Telemetría de ejemplo','Cargar imagen']
                if 'loaded_source' in st.session_state:
                    choices.insert(0,'Fuente del experimento cargado')
                source_choice = st.selectbox('Fuente de información',choices,key='src_kind',help=UI_HELP['source'])
                text = st.text_area('Texto a transmitir',demo_text().data.decode('utf-8'),height=145,key='src_text',help=UI_HELP['text'])
            with right:
                uploaded = st.file_uploader('Imagen: PNG, JPEG o BMP',type=['png','jpg','jpeg','bmp'],key='src_image',help=UI_HELP['upload'])
                st.caption('Se transmiten píxeles RGB, no el contenedor. Los píxeles con datos perdidos se marcan en gris; '
                           'en texto se representan con ?. El ejemplo en color tiene 64 × 64 píxeles (12288 bytes).')
        with tx_tab:
            a,b,c = st.columns(3)
            with a:
                cfg['compression'] = select('Compresión','compression',['none','huffman','arithmetic','lz77'])
                cfg['source_block_bytes'] = integer('Bytes originales por paquete','source_block_bytes',8,1024)
                cfg['lz_window'] = integer('Ventana LZ77 (bytes)','lz_window',1,65535)
            with b:
                cfg['coding'] = select('Protección de canal','coding',['none','hamming','secded','convolutional'])
                cfg['parity_bits'] = integer('Bits de paridad Hamming','parity_bits',2,8)
                cfg['interleaver_rows'] = integer('Filas de entrelazado (1 = desactivado)','interleaver_rows',1,64)
            with c:
                cfg['modulation'] = select('Modulación','modulation',['BPSK','QPSK','16-QAM'])
                cfg['decoder_decision'] = select('Decisión de Viterbi','decoder_decision',['hard','soft'])
                generators = st.text_input('Generadores G1,G2',','.join(defaults['generators']),key='cfg_generators',help=FIELD_HELP['generators'])
                cfg['decision_depth'] = integer('Profundidad Viterbi','decision_depth',1,128)
            st.caption('Decisión blanda sólo con convolucional. El entrelazado no añade bits. SECDED corrige '
                       'un error y detecta dos por palabra. La compresión incluye el coste de sus metadatos.')
        with channel_tab:
            a,b,c = st.columns(3)
            with a:
                cfg['channel'] = select('Escenario','channel',['known_flat','known_multipath','profile_epa','profile_eva',
                    'profile_eva_mobile','hidden_fixed','hidden_slow','hidden_switch','hidden_profile'])
                cfg['esn0_db'] = st.slider('Es/N0 (dB)',-20.,80.,float(defaults['esn0_db']),.5,key='cfg_esn0_db',help=FIELD_HELP['esn0_db'])
                cfg['noise_enabled'] = st.checkbox('Añadir ruido',value=defaults['noise_enabled'],key='cfg_noise_enabled',help=FIELD_HELP['noise_enabled'])
            with b:
                taps = st.text_input('Taps propios [[I,Q],…]',json.dumps(defaults['taps']),key='cfg_taps',help=FIELD_HELP['taps'])
                offset = st.text_input('Offset [I,Q]',json.dumps(defaults['offset']),key='cfg_offset',help=FIELD_HELP['offset'])
                cfg['seed'] = integer('Semilla del experimento','seed',0,2**32-1)
            with c:
                cfg['symbol_period_ns'] = st.number_input('Periodo de símbolo en perfiles (ns)',200.,2000.,
                    float(defaults['symbol_period_ns']),step=50.,key='cfg_symbol_period_ns',help=FIELD_HELP['symbol_period_ns'])
                cfg['doppler_hz'] = st.number_input('Doppler máximo aproximado (Hz)',0.,1000.,
                    float(defaults['doppler_hz']),step=5.,key='cfg_doppler_hz',help=FIELD_HELP['doppler_hz'])
                st.caption('EPA/EVA usan tablas publicadas y retardos redondeados. No son un simulador LTE/V2X completo. '
                           'Los escenarios ocultos ignoran los taps propios.')
        with rx_tab:
            a,b,c = st.columns(3)
            with a:
                cfg['equalizer'] = select('Ecualizador','equalizer',['direct','ls','lms','nlms','estimated_mmse','wiener_oracle'])
                cfg['equalizer_length'] = integer('Coeficientes del ecualizador','equalizer_length',1,64)
                cfg['delay'] = integer('Retardo de decisión','delay',0,63)
            with b:
                cfg['channel_memory'] = integer('Taps del modelo estimado','channel_memory',1,16)
                cfg['pilot_symbols'] = integer('Pilotos por entrenamiento','pilot_symbols',8,4096)
                cfg['pilot_interval'] = integer('Máximo de símbolos de datos entre entrenamientos','pilot_interval',8,65536)
            with c:
                cfg['channel_estimator'] = select('Estimador de canal','channel_estimator',['ls','ridge'])
                cfg['estimation_regularization'] = st.number_input('Regularización del canal',0.,10000.,
                    float(defaults['estimation_regularization']),step=.1,key='cfg_estimation_regularization',help=FIELD_HELP['estimation_regularization'])
                cfg['step'] = st.number_input('Paso LMS / factor NLMS',.00001,1.99,float(defaults['step']),
                                               format='%.5f',key='cfg_step',help=FIELD_HELP['step'])
                cfg['calibration_symbols'] = integer('Pilotos reservados para LLR','calibration_symbols',8,512)
                st.caption('LS regularizado penaliza taps, no el offset. LLR reserva pilotos para calibrar ganancia y ruido; '
                           'los datos no proporcionan etiquetas.')
        with delivery_tab:
            cfg['delivery_mode'] = select('Modo de entrega','delivery_mode',['visualize','reliable'])
            a,b,c = st.columns(3)
            with a:
                cfg['max_retransmissions'] = integer('Retransmisiones máximas por paquete','max_retransmissions',0,10)
            with b:
                cfg['feedback_symbols'] = integer('Duración de ACK/NACK (símbolos)','feedback_symbols',1,4096)
            with c:
                cfg['turnaround_symbols'] = integer('Espera de retorno/procesamiento (símbolos)','turnaround_symbols',0,4096)
            st.caption('Retorno ideal, con coste. Se hace un primer envío y las retransmisiones permitidas. '
                       'Al agotarlas queda un borrado. Visualizar errores realiza un solo envío sin coste de retorno.')
        submitted = st.form_submit_button('Transmitir',type='primary')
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
with status:
    if result is None:
        st.caption('Elige un punto de partida o configura el enlace y pulsa Transmitir. Cada pestaña cabe en una vista compacta.')
    else:
        m = result.metrics
        cols = st.columns(5)
        cols[0].metric('BER tras FEC',f"{m['ber_after_fec']:.3g}",help=UI_HELP['ber'])
        cols[1].metric('Paquetes incorrectos',f"{100*m['packet_error_rate']:.1f} %",help=UI_HELP['per'])
        cols[2].metric('Bits útiles / uso',f"{m['goodput_exact_blocks_bits_per_use']:.3f}",help=UI_HELP['goodput'])
        cols[3].metric('Retransmisiones',m.get('retransmissions',0),help=UI_HELP['retries'])
        cols[4].metric('Reconstrucción exacta','Sí' if m['exact_reconstruction'] else 'No',help=UI_HELP['exact'])
        st.caption('Resultado de la última transmisión: cambiar controles prepara el siguiente ensayo y conserva estos resultados.')

with destination:
    if result is None:
        st.info('Transmite para comparar origen y destino.')
    else:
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
