"""Objetivos empíricos y preservación de la configuración entre semillas."""
from types import SimpleNamespace
import json
from pathlib import Path
import pytest
from tdi.final_project.config import LinkConfig
from tdi.final_project.sources import text_source
from tdi.final_project.presets import presets
from tdi.final_project.evaluation import evaluate_design,DesignGoals
import tdi.final_project.evaluation as evaluation


def test_all_starting_points_are_valid():
    for config in presets().values():
        assert config.validate()==config
    assert DesignGoals(goodput_min=10).validate().goodput_min==10


def test_goals_use_observations_and_export_each_seed(tmp_path,monkeypatch):
    seeds = []
    outcomes = iter([.1,.2,.3])
    def simulate(source,config):
        seeds.append(config.seed)
        return SimpleNamespace(metrics={'packets':10,'packet_error_rate':next(outcomes),
            'goodput_exact_blocks_bits_per_use':.5,'mean_packet_latency_symbols':100.,
            'exact_reconstruction':False})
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
    at.selectbox(key='cfg_coding').select('convolutional').run()
    at.selectbox(key='cfg_decoder_decision').select('soft').run()
    at.selectbox(key='cfg_coding').select('hamming').run()
    assert at.selectbox(key='cfg_decoder_decision').value=='hard'
    assert at.number_input(key='cfg_calibration_symbols').proto.disabled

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
    from tdi.final_project.reporting import list_experiments
    base = tmp_path/'ensayos'
    monkeypatch.setenv('TDI_RESULTS_DIR',str(base))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    at.text_area(key='src_text').set_value('Prueba breve')
    at.number_input(key='cfg_seed').set_value(101)
    at.text_input(key='simulation_name').set_value('Primera simulación')
    at.button(key='run').click().run()
    assert not at.exception
    first, = list_experiments(base)
    assert at.session_state['section']=='Resultados'
    assert at.session_state['result_folder']==first
    assert not (first/'evaluacion.json').exists()
    assert json.loads((first/'configuracion.json').read_text(encoding='utf-8'))['config']['seed']==101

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
    at.selectbox(key='result_folder').select(first).run()
    assert not at.exception
    assert not at.error
    assert at.session_state['selected_simulation']==first
