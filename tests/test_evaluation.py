"""Objetivos empíricos y preservación de la configuración entre semillas."""
from types import SimpleNamespace
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import pytest
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import text_source
from tdi.final_project.presets import presets
from tdi.final_project.evaluation import evaluate_design,DesignGoals
from tdi.final_project.result_views import aggregate_metrics,case_requirement_checks
import tdi.final_project.evaluation as evaluation


def test_all_starting_points_are_valid():
    for config in presets().values():
        assert config.validate()==config
    assert DesignGoals(goodput_min=10).validate().goodput_min==10


def test_case_requirement_checks_use_seed_means_and_count_all_missed_deadlines():
    first = {'packet_error_rate':0.,'goodput_mbps':2.4,'mean_packet_latency_ms':.8,
             'first_frame_bit_ratio':.8,'first_attempt_packet_error_rate':.09,'late_or_lost_packets':0}
    second = {**first,'first_attempt_packet_error_rate':.05,'late_or_lost_packets':1}
    assert all(check[-1] for check in case_requirement_checks('reference_case_a',[first,second]))
    assert case_requirement_checks('hidden_case_b',[first,second])[-1][-1]
    deadline = case_requirement_checks('hidden_case_c',[first,second])[-1]
    assert deadline[1]==1 and not deadline[-1]


def test_goals_use_observations_and_export_each_seed(tmp_path,monkeypatch):
    seeds = []
    outcomes = iter([.1,.2,.3])
    def simulate(source,config):
        seeds.append(config.seed)
        return SimpleNamespace(metrics={'packets':10,'packet_error_rate':next(outcomes),
            'goodput_exact_blocks_bits_per_use':.5,'mean_packet_latency_symbols':100.,
            'channel_uses':1000,'exact_reconstruction':False})
    saved = []
    def save(result,base,label):
        saved.append(label)
        return base/label
    monkeypatch.setattr(evaluation,'simulate',simulate)
    monkeypatch.setattr(evaluation,'save_experiment',save)
    config = LinkConfig(seed=10)
    report,folder = evaluate_design(text_source('Prueba'),config,DesignGoals(.25,.4,200),3,tmp_path)
    assert seeds==[10,11,12] and len(saved)==3 and config.seed==10
    assert report['all_met_in_sample']
    assert report['summary']['packet_error_rate']['mean']==pytest.approx(.2)
    assert report['summary']['packet_error_rate']['std_between_runs']==pytest.approx(.1)
    assert report['summary']['goodput_mbps']['mean']==pytest.approx(2.)
    assert report['summary']['mean_packet_latency_ms']['mean']==pytest.approx(.025)
    assert json.loads((folder/'evaluacion.json').read_text(encoding='utf-8'))['trials']==3


@pytest.mark.parametrize('goals',[DesignGoals(-.1),DesignGoals(goodput_min=-1),
    DesignGoals(latency_max_symbols=float('inf'))])
def test_invalid_goals_rejected(goals):
    with pytest.raises(ValueError):
        goals.validate()


def test_gui_dependencies_and_reset(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    assert at.number_input(key='cfg_rs_parity_bytes').proto.disabled
    assert at.text_input(key='cfg_generators').proto.disabled
    at.selectbox(key='cfg_coding').select('reed_solomon').run()
    assert not at.number_input(key='cfg_rs_parity_bytes').proto.disabled
    assert at.number_input(key='cfg_parity_bits').proto.disabled
    assert at.selectbox(key='cfg_equalizer').options==[
        'Compensación sin cancelar ecos','LS con pilotos','ZF estimado','MMSE · canal estimado',
        'LMS','DFE con pilotos','Wiener · referencia ideal',
    ]
    assert not any(w.key=='cfg_decoder_decision' for w in at.selectbox)
    assert not any(w.key=='cfg_calibration_symbols' for w in at.number_input)
    at.selectbox(key='cfg_coding').select('convolutional').run()
    assert not at.number_input(key='cfg_decision_depth').proto.disabled
    at.selectbox(key='cfg_equalizer').select('lms').run()
    assert not at.checkbox(key='cfg_decision_directed').proto.disabled
    assert at.number_input(key='cfg_dfe_feedback_length').proto.disabled
    at.selectbox(key='cfg_equalizer').select('dfe').run()
    assert not at.number_input(key='cfg_dfe_feedback_length').proto.disabled
    assert at.number_input(key='cfg_step').proto.disabled
    assert at.checkbox(key='cfg_decision_directed').proto.disabled

    at.selectbox(key='cfg_compression').select('lz77').run()
    at.number_input(key='cfg_lz_window').set_value(50)
    at.number_input(key='trials').set_value(5)
    at.button(key='reset_parameters').click().run()
    assert not at.exception
    assert at.selectbox(key='cfg_compression').value=='none'
    assert at.number_input(key='cfg_lz_window').value==LinkConfig().lz_window
    assert at.number_input(key='trials').value==1


def test_gui_saves_named_simulations_and_opens_results(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    from tdi.final_project.reporting import export_results_zip,list_experiments
    base = tmp_path/'ensayos'
    monkeypatch.setenv('TDI_RESULTS_DIR',str(base))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    at.text_area(key='src_text').set_value('Prueba breve <b>literal</b>')
    at.number_input(key='cfg_seed').set_value(101)
    at.text_input(key='simulation_name').set_value('Primera simulación')
    at.button(key='run').click().run()
    assert not at.exception
    first, = list_experiments(base)
    assert at.session_state['section']=='Resultados'
    assert at.session_state['result_folder']==first
    assert not (first/'evaluacion.json').exists()
    assert json.loads((first/'configuracion.json').read_text(encoding='utf-8'))['config']['seed']==101
    assert json.loads((first/'configuracion.json').read_text(encoding='utf-8'))['config']['decoder_decision']=='hard'
    html = (first/'resultados.html').read_text(encoding='utf-8')
    assert 'Prueba breve &lt;b&gt;literal&lt;/b&gt;' in html
    assert 'href="metricas.csv"' in html and 'src="constelacion.png"' in html
    for stem in ('amplitud','ber_etapas','per_intentos'):
        assert (first/f'{stem}.png').read_bytes().startswith(b'\x89PNG')
        assert (first/f'{stem}.pdf').read_bytes().startswith(b'%PDF')

    at.session_state['section']='Configuración del sistema'
    at.run()
    at.selectbox(key='cfg_modulation').select('BPSK')
    at.number_input(key='trials').set_value(2)
    at.text_input(key='simulation_name').set_value('Serie de dos semillas')
    at.button(key='run').click().run()
    assert not at.exception
    assert not at.error
    saved = at.session_state['result_folder']
    assert set(list_experiments(base))=={first,saved}
    report = json.loads((saved/'evaluacion.json').read_text(encoding='utf-8'))
    assert report['trials']==2 and 'goals' not in report
    assert report['config']['modulation']=='BPSK'
    second, = (saved/'repeticiones').iterdir()
    assert json.loads((second/'configuracion.json').read_text(encoding='utf-8'))['config']['seed']==102
    html = (saved/'resultados.html').read_text(encoding='utf-8')
    assert 'Todas las semillas (2)' in html and 'src="ber_semillas.png"' in html
    assert f'href="{second.relative_to(saved).as_posix()}/resultados.html"' in html
    assert 'Semilla 102' in (second/'resultados.html').read_text(encoding='utf-8')
    assert not list(saved.rglob('*.py'))
    metric = {m.label:m.value for m in at.metric}
    assert metric['Reconstrucción exacta'].endswith(' de 2')
    assert all(m.proto.show_border for m in at.metric)
    assert any(h.value=='BER, error de paquete y coste por semilla' for h in at.subheader)
    for stem in ('ber_semillas','per_semillas','coste_semillas'):
        assert (saved/f'{stem}.png').read_bytes().startswith(b'\x89PNG')
        assert (saved/f'{stem}.pdf').read_bytes().startswith(b'%PDF')
    (first/'imagen_ajena.png').write_bytes(b'archivo ajeno')
    with ZipFile(BytesIO(export_results_zip([first,saved]))) as archive:
        names = {Path(name) for name in archive.namelist()}
        assert {name.parts[0] for name in names}=={first.name,saved.name}
        assert {name for name in names if name.suffix=='.json'}=={
            Path(folder.name)/'configuracion.json' for folder in (first,saved)
        }
        assert {name.suffix for name in names}=={'.json','.png','.pdf'}
        assert not any('codigo' in name.parts or name.name=='imagen_ajena.png' for name in names)
        assert Path(first.name)/'constelacion.png' in names
        assert Path(saved.name)/'ber_semillas.png' in names
        assert Path(saved.name)/second.relative_to(saved)/'constelacion.png' in names
    (second/'amplitud.png').unlink()
    at.selectbox(key=f'seed_{saved.name}').select(102).run()
    assert not at.exception
    assert not at.error
    assert any('Semilla 102 ·' in caption.value for caption in at.caption)
    assert any(h.value=='Constelación y distribución de amplitud' for h in at.subheader)
    assert (second/'amplitud.png').read_bytes().startswith(b'\x89PNG')
    at.selectbox(key='result_folder').select(first).run()
    assert not at.exception
    assert not at.error
    assert at.session_state['selected_simulation']==first


def test_gui_opens_new_results_when_old_experiment_is_inaccessible(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    base = tmp_path/'ensayos'
    old = base/'simulacion_anterior'
    old.mkdir(parents=True)
    read_marker = Path.open

    def deny_old_marker(path, *args, **kwargs):
        if path==old/'experimento.json':
            raise PermissionError(13,'Acceso denegado',str(path))
        return read_marker(path,*args,**kwargs)

    monkeypatch.setattr(Path,'open',deny_old_marker)
    monkeypatch.setenv('TDI_RESULTS_DIR',str(base))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    at.text_area(key='src_text').set_value('Texto breve')
    at.selectbox(key='cfg_equalizer').select('dfe')
    at.text_input(key='simulation_name').set_value('Prueba DFE')
    at.button(key='run').click().run()
    assert not at.exception and not at.error
    assert any('permisos de lectura: 1' in warning.value for warning in at.warning)
    folder = at.session_state['result_folder']
    assert folder!=old and old.is_dir()
    settings = json.loads((folder/'configuracion.json').read_text(encoding='utf-8'))['config']
    assert settings['equalizer']=='dfe' and settings['dfe_feedback_length']==3


def test_series_rates_use_combined_denominators():
    first = {'errors_before_fec':12,'bits_before_fec':120,'errors_after_fec':2,'bits_after_fec':100,
             'packets':2,'incorrect_packets':0,'useful_bits':128,'channel_uses':200,'retransmissions':0,
             'crc_failed_attempts':1,'mean_packet_latency_symbols':100}
    second = {**first,'errors_before_fec':45,'bits_before_fec':350,'errors_after_fec':18,
              'bits_after_fec':300,'incorrect_packets':1,'useful_bits':64,'channel_uses':500,
              'mean_packet_latency_symbols':250}
    summary = aggregate_metrics([first,second])
    assert summary['ber_after_fec']==pytest.approx(20/400)
    assert summary['packet_error_rate']==pytest.approx(1/4)
    assert summary['goodput_exact_blocks_bits_per_use']==pytest.approx(192/700)
    assert summary['mean_packet_latency_symbols']==175
