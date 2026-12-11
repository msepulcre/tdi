"""Panel local: python -m streamlit run app_proyecto_final.py"""
from io import BytesIO
import json
import os
from pathlib import Path
import zipfile
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import streamlit as st
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import demo_text,demo_image,text_source,image_source
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import (save_experiment,load_experiment,list_experiments,
                                         figures,received_text,received_image)

ROOT = Path(__file__).resolve().parent
RESULTS = Path(os.environ.get('TDI_RESULTS_DIR',ROOT/'resultados/proyecto_final'))
st.set_page_config(page_title='TDI · Laboratorio de comunicaciones',layout='wide')
st.title('Laboratorio de comunicaciones extremo a extremo')
st.write('Configura el enlace, transmite y compara la información recibida. Guarda cada ensayo para tu informe.')
defaults = {**LinkConfig().to_dict(),**st.session_state.get('defaults',{})}


def select(label,field,options):
    names = {'none':'Desactivado','huffman':'Huffman','arithmetic':'Aritmética','lz77':'LZ77',
             'hamming':'Hamming','convolutional':'Convolucional',
             'known_flat':'Conocido · sin memoria','known_multipath':'Conocido · multitrayecto',
             'hidden_fixed':'Oculto · fijo','hidden_slow':'Oculto · cambio lento',
             'hidden_switch':'Oculto · cambio brusco','direct':'Calibrado, sin ecualización',
             'ls':'Ecualizador LS','lms':'LMS','nlms':'NLMS',
             'wiener_oracle':'Wiener · referencia de canal conocido',
             'visualize':'Visualizar información con errores',
             'reliable':'Entrega con CRC y retransmisiones'}
    return st.selectbox(label,options,index=options.index(defaults[field]),
                        format_func=lambda value:names.get(value,value),key='cfg_'+field)


def integer(label,field,minimum,maximum):
    return int(st.number_input(label,min_value=minimum,max_value=maximum,
                               value=defaults[field],step=1,key='cfg_'+field))


with st.sidebar:
    st.header('Experimentos guardados')
    saved = list_experiments(RESULTS)
    selected = st.selectbox('Selecciona un experimento',saved,format_func=lambda p:p.name,
                            disabled=not saved)
    if st.button('Cargar fuente y configuración',disabled=not saved):
        try:
            source,loaded = load_experiment(selected)
            for key in list(st.session_state):
                if key.startswith('cfg_'):
                    del st.session_state[key]
            st.session_state['defaults'] = loaded.to_dict()
            st.session_state['loaded_source'] = source
            st.rerun()
        except (OSError,ValueError,KeyError) as error:
            st.error(str(error))
    comparisons = st.multiselect('Comparar experimentos',saved,format_func=lambda p:p.name)
    if comparisons:
        rows = []
        for folder in comparisons:
            metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8'))
            cfg = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))['config']
            rows.append({'experimento':folder.name,'modulación':cfg['modulation'],
                         'compresión':cfg['compression'],'FEC':cfg['coding'],
                         'modo':cfg.get('delivery_mode','visualize'),
                         'BER tras FEC':metrics['ber_after_fec'],
                         'error de paquete':metrics['packet_error_rate'],
                         'retransmisiones':metrics.get('retransmissions',0),
                         'latencia media (símbolos)':metrics.get('mean_packet_latency_symbols'),
                         'bits útiles/uso':metrics['goodput_exact_blocks_bits_per_use']})
        st.dataframe(rows,hide_index=True)

with st.form('transmission'):
    source_options = ['Texto','Imagen de ejemplo','Cargar imagen']
    if 'loaded_source' in st.session_state:
        source_options.insert(0,'Fuente del experimento cargado')
    source_choice = st.selectbox('Fuente de información',source_options)
    text = st.text_area('Texto a transmitir',demo_text().data.decode('utf-8'),height=100)
    uploaded = st.file_uploader('Imagen (se transmiten sus píxeles grises)',type=['png','jpg','jpeg','bmp'])
    cfg = dict(defaults)
    a,b,c = st.columns(3)
    with a:
        st.subheader('Transmisor')
        cfg['compression'] = select('Compresión','compression',['none','huffman','arithmetic','lz77'])
        cfg['source_block_bytes'] = integer('Bytes originales por paquete','source_block_bytes',8,1024)
        cfg['lz_window'] = integer('Ventana LZ77 (bytes)','lz_window',1,65535)
        cfg['coding'] = select('Protección de canal','coding',['none','hamming','convolutional'])
        cfg['parity_bits'] = integer('Bits de paridad Hamming','parity_bits',2,8)
        generators = st.text_input('Generadores convolucionales (G1,G2)',','.join(defaults['generators']),key='cfg_generators')
        cfg['decision_depth'] = integer('Profundidad Viterbi','decision_depth',1,128)
        cfg['modulation'] = select('Modulación','modulation',['BPSK','QPSK','16-QAM'])
    with b:
        st.subheader('Canal')
        cfg['channel'] = select('Escenario','channel',['known_flat','known_multipath','hidden_fixed','hidden_slow','hidden_switch'])
        taps = st.text_input('Canal conocido: taps [[I,Q],…]',json.dumps(defaults['taps']),key='cfg_taps')
        offset = st.text_input('Offset [I,Q]',json.dumps(defaults['offset']),key='cfg_offset')
        cfg['noise_enabled'] = st.checkbox('Añadir ruido',value=defaults['noise_enabled'],key='cfg_noise_enabled')
        cfg['esn0_db'] = st.slider('Es/N0 (dB)',-20.,80.,float(defaults['esn0_db']),.5,key='cfg_esn0_db')
        cfg['seed'] = integer('Semilla del experimento','seed',0,2**32-1)
        st.caption('Energía media de constelación = 1. Los taps no se renormalizan. Los escenarios ocultos ignoran los taps indicados.')
    with c:
        st.subheader('Receptor')
        cfg['equalizer'] = select('Método','equalizer',['direct','ls','lms','nlms','wiener_oracle'])
        cfg['channel_memory'] = integer('Taps del modelo estimado','channel_memory',1,16)
        cfg['equalizer_length'] = integer('Coeficientes del ecualizador','equalizer_length',1,64)
        cfg['delay'] = integer('Retardo de decisión','delay',0,63)
        cfg['pilot_symbols'] = integer('Pilotos por entrenamiento','pilot_symbols',8,4096)
        cfg['pilot_interval'] = integer('Máximo de símbolos de datos entre entrenamientos','pilot_interval',8,65536)
        cfg['step'] = st.number_input('Paso LMS / factor NLMS',min_value=.00001,max_value=1.99,
                                    value=float(defaults['step']),format='%.5f',key='cfg_step')
    st.subheader('Entrega y retransmisiones')
    cfg['delivery_mode'] = select('Modo de entrega','delivery_mode',['visualize','reliable'])
    delivery,feedback,waiting = st.columns(3)
    with delivery:
        cfg['max_retransmissions'] = integer('Retransmisiones máximas por paquete','max_retransmissions',0,10)
    with feedback:
        cfg['feedback_symbols'] = integer('Duración de ACK/NACK (símbolos)','feedback_symbols',1,4096)
    with waiting:
        cfg['turnaround_symbols'] = integer('Espera de retorno/procesamiento (símbolos)','turnaround_symbols',0,4096)
    st.caption('En entrega con CRC se realiza un primer envío y, si hace falta, las retransmisiones permitidas. '
               'El retorno ACK/NACK es ideal; su duración y la espera cuentan en el coste. '
               'Estos tres controles no añaden coste en el modo de visualizar errores.')
    submitted = st.form_submit_button('Transmitir',type='primary')
    if submitted:
        try:
            cfg['generators'] = tuple(part.strip() for part in generators.split(','))
            cfg['taps'] = json.loads(taps)
            cfg['offset'] = json.loads(offset)
            configuration = LinkConfig.from_dict(cfg)
            if source_choice=='Fuente del experimento cargado':
                data = st.session_state['loaded_source']
            elif source_choice=='Texto':
                data = text_source(text)
            elif source_choice=='Imagen de ejemplo':
                data = demo_image()
            else:
                if uploaded is None:
                    raise ValueError('Selecciona una imagen')
                with Image.open(uploaded) as image:
                    data = image_source(image)
            with st.spinner('Transmitiendo y recibiendo…'):
                st.session_state['result'] = simulate(data,configuration)
            st.session_state.pop('saved_path',None)
        except (ValueError,TypeError,OSError,np.linalg.LinAlgError) as error:
            st.error(f'No se ha podido ejecutar: {error}')

result = st.session_state.get('result')
if result is not None:
    st.subheader('Resultado de la última transmisión')
    st.caption('Estos resultados pertenecen a la configuración ejecutada. Cambiar controles prepara el siguiente ensayo.')
    metrics = result.metrics
    cols = st.columns(4)
    cols[0].metric('BER tras FEC',f"{metrics['ber_after_fec']:.3g}")
    cols[1].metric('Paquetes incorrectos',f"{100*metrics['packet_error_rate']:.1f} %")
    cols[2].metric('Bits útiles / uso de canal',f"{metrics['goodput_exact_blocks_bits_per_use']:.3f}")
    cols[3].metric('Reconstrucción exacta','Sí' if metrics['exact_reconstruction'] else 'No')
    if metrics.get('delivery_mode')=='reliable':
        delivery_cols = st.columns(4)
        delivery_cols[0].metric('Retransmisiones',metrics['retransmissions'])
        delivery_cols[1].metric('Paquetes sin entregar',metrics['exhausted_packets'])
        delivery_cols[2].metric('Latencia media / paquete',f"{metrics['mean_packet_latency_symbols']:.0f} símbolos")
        control_cost = metrics['feedback_channel_uses']+metrics['turnaround_channel_uses']
        delivery_cols[3].metric('Coste de retorno y espera',f'{control_cost} símbolos')
        st.caption(f"Paquetes no entregados exactamente: {100*metrics['first_attempt_packet_error_rate']:.1f} % "
                   f"en el primer intento; {100*metrics['packet_error_rate']:.1f} % al finalizar.")
        if metrics['exhausted_packets']:
            st.warning('Se ha agotado el límite de intentos en algunos paquetes. Su información queda marcada como perdida.')
    if metrics['diverged_chunks']:
        st.warning('El algoritmo adaptativo ha divergido. Los bloques afectados se marcan como perdidos.')
    left,right = st.columns(2)
    if result.source.kind=='text':
        left.text_area('Original',result.source.data.decode('utf-8',errors='replace'),height=150,disabled=True)
        right.text_area('Recibido (? = bloque perdido o rechazado)',received_text(result),height=150,disabled=True)
    elif result.source.kind=='image':
        left.image(np.frombuffer(result.source.data,dtype=np.uint8).reshape(result.source.shape),caption='Original',clamp=True)
        right.image(received_image(result),caption='Recibida: gris en bloques no entregados',clamp=True)
    for title,fig in figures(result).items():
        st.pyplot(fig)
        plt.close(fig)
    with st.expander('Métricas, paquetes y configuración ejecutada'):
        st.json(metrics)
        st.dataframe(result.packets,hide_index=True)
        if getattr(result,'attempts',[]):
            st.dataframe(result.attempts,hide_index=True)
        st.json(result.config.to_dict())
    label = st.text_input('Nombre del ensayo','experimento')
    if st.button('Guardar experimento con CSV y gráficas'):
        try:
            st.session_state['saved_path'] = save_experiment(result,RESULTS,label)
            st.rerun()
        except (OSError,ValueError) as error:
            st.error(f'No se ha podido guardar: {error}')
    path = st.session_state.get('saved_path')
    if path:
        st.success(f'Guardado: {path.name}')
        archive = BytesIO()
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zipped:
            for file in path.rglob('*'):
                if file.is_file():
                    zipped.write(file,file.relative_to(path))
        st.download_button('Descargar ensayo completo (ZIP)',archive.getvalue(),file_name=path.name+'.zip')
