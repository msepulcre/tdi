"""RGB, compatibilidad gris, borrados y ayudas visibles junto a cada campo."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import json
import numpy as np
from PIL import Image
import pytest
from tdi.final_project.sources import Source,image_source,demo_image
from tdi.final_project.config import LinkConfig
from tdi.final_project.help_text import FIELD_HELP
from tdi.final_project.simulation import simulate
from tdi.final_project.reporting import received_image,save_experiment,load_experiment


def test_rgb_order_round_trip_and_complete_export(tmp_path):
    pixels = np.array([[[255,0,0],[0,255,0]],[[0,0,255],[12,34,56]]],dtype=np.uint8)
    source = image_source(Image.fromarray(pixels))
    assert source.shape==(2,2,3) and source.data[:6]==bytes([255,0,0,0,255,0])
    result = simulate(source,LinkConfig(noise_enabled=False,source_block_bytes=8))
    assert np.array_equal(received_image(result),pixels)
    assert result.metrics['image_pixels']==4 and result.metrics['delivered_pixels']==4
    assert result.metrics['image_mse_on_delivered_pixels']==0
    folder = save_experiment(result,tmp_path)
    assert load_experiment(folder)[0]==source
    assert np.array_equal(np.asarray(Image.open(folder/'original.png')),pixels)
    assert np.array_equal(np.asarray(Image.open(folder/'recibida.png')),pixels)
    assert np.asarray(Image.open(folder/'bloques_perdidos.png')).shape==(2,2)
    assert not (folder/'codigo').exists()
    assert 'src="recibida.png"' in (folder/'resultados.html').read_text(encoding='utf-8')


def test_partial_rgb_pixel_is_marked_entirely_gray():
    source = image_source(np.array([[[1,2,3],[4,5,6]]],dtype=np.uint8))
    result = SimpleNamespace(source=source,reconstructed=bytes([7,8,9,10,11,12]),
                             valid_bytes=np.array([True,False,True,True,True,True]))
    assert np.array_equal(received_image(result),[[[128,128,128],[10,11,12]]])


def test_color_mse_uses_only_complete_pixels(monkeypatch):
    # Un tamaño de paquete no múltiplo de tres puede cortar un píxel RGB.
    import tdi.final_project.simulation as simulation
    source = image_source(np.arange(24,dtype=np.uint8).reshape(2,4,3))
    original_decode = simulation.decode_frame
    calls = []
    def decode(frame,limit):
        calls.append(1)
        return (None,False) if len(calls)==1 else original_decode(frame,limit)
    monkeypatch.setattr(simulation,'decode_frame',decode)
    result = simulate(source,LinkConfig(source_block_bytes=8,noise_enabled=False))
    assert result.metrics['delivered_pixels']==5  # 8 bytes perdidos afectan a 3 píxeles.
    assert result.metrics['image_mse_on_delivered_pixels']==0
    assert np.all(received_image(result).reshape(-1,3)[:3]==128)


def test_gray_still_loads_with_old_schema(tmp_path):
    source = image_source(np.arange(16,dtype=np.uint8).reshape(4,4))
    folder = save_experiment(simulate(source,LinkConfig(noise_enabled=False)),tmp_path)
    envelope = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))
    envelope['schema'] = 1
    (folder/'configuracion.json').write_text(json.dumps(envelope),encoding='utf-8')
    restored,_ = load_experiment(folder)
    assert restored==source and len(restored.shape)==2


@pytest.mark.parametrize('shape',[(2,2,4),(2,2,1),(2,),(-1,4)])
def test_invalid_image_dimensions_rejected(shape):
    with pytest.raises(ValueError):
        Source(bytes(16),'image',shape)


def test_demo_is_color_and_help_covers_every_parameter():
    sample = demo_image()
    assert sample.shape==(64,64,3) and len(sample.data)==12288
    array = np.frombuffer(sample.data,np.uint8).reshape(sample.shape)
    assert np.any(array[:,:,0]!=array[:,:,1])
    assert set(FIELD_HELP)==set(LinkConfig().to_dict())-{'decoder_decision','calibration_symbols','legacy_case_model'}


def test_gui_fields_have_help_and_manual_available(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    root = Path(__file__).resolve().parents[1]
    at = AppTest.from_file(str(root/'app_proyecto_final.py'),default_timeout=45).run()
    assert not at.exception
    scenarios = at.selectbox(key='cfg_channel').options
    assert scenarios==[
        'Plano','Multitrayecto',
        'Multitrayecto · caso A','Desconocido · caso A',
        'EVA publicado · caso B','Desconocido · caso B',
        'EPA publicado · caso C','Desconocido · caso C',
    ]
    for collection in (at.selectbox,at.number_input,at.slider,at.checkbox,at.text_input,at.text_area,at.multiselect):
        for field in collection:
            assert field.proto.help,field.label
    at.session_state['section']='Guía'
    at.run()
    assert not at.exception
    manual = [element for element in at.get('html') if 'id="tdi-manual"' in element.proto.body]
    assert len(manual)==1
    html = manual[0].proto.body
    assert all(f'<h3>{key}</h3>' in html for key in FIELD_HELP)
    assert all(word not in html.lower() for word in ('nlms','r13','llr','decisión blanda'))
    assert '<iframe' not in html and '<script' not in html


@pytest.mark.parametrize(('channel','name','rate','snr','ack','wait','filename'),[
    ('reference_case_a','Quijote de prueba',3,10.,4000,8000,'quijote_prueba.txt'),
    ('hidden_case_a','Quijote de prueba',2,10.,4000,8000,'quijote_prueba.txt'),
    ('reference_case_b','Imagen de ejemplo',3,14.,8000,16000,None),
    ('hidden_case_b','Imagen de ejemplo',5,19.,8000,16000,None),
    ('reference_case_c','Telemetría de ejemplo',2,15.,4000,512000,'telemetria_prueba.csv'),
    ('hidden_case_c','Telemetría de ejemplo',3,13.,4000,512000,'telemetria_prueba.csv'),
])
def test_gui_case_saves_fixed_conditions_and_selected_speed(tmp_path,monkeypatch,channel,name,rate,snr,ack,wait,filename):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    root = Path(__file__).resolve().parents[1]
    at = AppTest.from_file(str(root/'app_proyecto_final.py'),default_timeout=90).run()
    at.selectbox(key='cfg_channel').select(channel).run()
    assert any(item.value==name for item in at.markdown)
    assert not any(field.key=='cfg_esn0_db' for field in at.number_input)
    assert any(item.value.startswith(f'Referencia: {snr:g} dB a ') for item in at.caption)
    at.selectbox(key='case_rate').select(rate).run()
    at.text_input(key='simulation_name').set_value(channel)
    at.button(key='run').click().run()
    assert not at.exception and not at.error
    folder = at.session_state['result_folder']
    source,config = load_experiment(folder)
    assert source.data==((root/'datos/proyecto_final'/filename).read_bytes() if filename else demo_image().data)
    assert config.symbol_period_ns==pytest.approx(1000/rate)
    assert config.delivery_mode=='reliable' and config.max_retransmissions==3
    assert config.feedback_symbols*config.symbol_period_ns==pytest.approx(ack)
    assert config.turnaround_symbols*config.symbol_period_ns==pytest.approx(wait)
    assert config.noise_enabled and config.offset==(0.,0.) and config.esn0_db==snr
    metrics = json.loads((folder/'metricas.json').read_text(encoding='utf-8'))
    assert metrics['gross_bitrate_mbps']==pytest.approx(2*rate)
    assert {'Tasa bruta (Mbit/s)','Tasa útil (Mbit/s)','Latencia media (ms)'} <= {m.label for m in at.metric}
    assert any(item.value=='Requisitos del caso' for item in at.subheader)
    html = (folder/'resultados.html').read_text(encoding='utf-8')
    assert 'Requisitos del caso' in html and 'condiciones de operación distintas' not in html


def test_legacy_mobile_case_uses_the_effective_symbol_period(tmp_path):
    from tdi.final_project.result_views import run_metrics
    source = Source(b'Canal movil')
    cfg = LinkConfig(channel='hidden_case_b',symbol_period_ns=500.,noise_enabled=False)
    folder = save_experiment(simulate(source,cfg),tmp_path)
    config_path = folder/'configuracion.json'
    envelope = json.loads(config_path.read_text(encoding='utf-8'))
    envelope['schema'] = 3
    envelope['config']['symbol_period_ns'] = 250.
    config_path.write_text(json.dumps(envelope),encoding='utf-8')
    metrics_path = folder/'metricas.json'
    original = json.loads(metrics_path.read_text(encoding='utf-8'))
    physical = {'gross_bitrate_mbps','goodput_mbps','mean_packet_latency_ms','transfer_duration_ms'}
    metrics_path.write_text(json.dumps({k:v for k,v in original.items() if k not in physical}),encoding='utf-8')
    _,loaded = load_experiment(folder)
    assert loaded.symbol_period_ns==500.
    metrics = run_metrics(folder)
    assert all(metrics[key]==pytest.approx(original[key]) for key in physical)


@pytest.mark.parametrize(('option','filename','size'),[
    ('Quijote de prueba','quijote_prueba.txt',5056),
    ('Telemetría de ejemplo','telemetria_prueba.csv',1668),
])
def test_gui_uses_the_complete_common_source(tmp_path,monkeypatch,option,filename,size):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    root = Path(__file__).resolve().parents[1]
    at = AppTest.from_file(str(root/'app_proyecto_final.py'),default_timeout=45).run()
    at.selectbox(key='src_kind').select(option)
    at.text_input(key='simulation_name').set_value(option)
    at.button(key='run').click().run()
    assert not at.exception
    data = (at.session_state['result_folder']/'fuente.bin').read_bytes()
    assert data==(root/'datos/proyecto_final'/filename).read_bytes()
    assert len(data)==size
