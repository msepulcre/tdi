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


def test_gui_applies_preset_to_widget_values(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('TDI_RESULTS_DIR',str(tmp_path/'ensayos'))
    app = Path(__file__).resolve().parents[1]/'app_proyecto_final.py'
    at = AppTest.from_file(str(app),default_timeout=45).run()
    at.selectbox(key='preset_choice').select('Texto · LZ77 y convolucional')
    next(b for b in at.button if b.label=='Aplicar punto de partida').click().run()
    assert not at.exception
    assert at.selectbox(key='cfg_compression').value=='lz77'
    assert at.selectbox(key='cfg_coding').value=='convolutional'
    assert at.selectbox(key='cfg_decoder_decision').value=='soft'
    next(b for b in at.button if b.label=='Transmitir').click().run()
    assert not at.exception
    assert at.session_state['result'].config.decoder_decision=='soft'
