from pathlib import Path

from streamlit.testing.v1 import AppTest

from reactwin.app import sidebar, tab_simulation
from reactwin.configs.config_loader import load_config

APP = Path(__file__).parents[1] / "reactwin/app/main.py"


def test_tabs_share_config_and_refresh_report(monkeypatch):
    cfg = load_config()
    cfg.initial_conditions.C_E0 = 0.3
    cfg.initial_conditions.C_W0 = 0.1
    cfg.safety.X_min = 0.2
    cfg.scaleup.volumes = [10, 50]
    cfg.report.author = "Demo"
    cfg.report.include_plots = False
    monkeypatch.setattr(sidebar, "load_config", lambda: cfg.model_copy(deep=True))

    app = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not app.exception and not app.error
    assert len(app.tabs) == 4
    result = app.session_state["result"]
    assert result.C_E[0] == 0.3 and result.C_W[0] == 0.1
    assert "20.0%" in app.get("html")[0].proto.body
    table = app.dataframe[0].value
    assert list(table["Volume [L]"]) == [10, 50]
    assert table.iloc[0]["Final Conversion [%]"] == round(result.final_conversion * 100, 2)

    app.button[0].click().run()
    assert not app.exception and len(app.get("download_button")) == 1
    html, markdown, filename = app.session_state["generated_report"]
    assert filename.endswith(".html")
    assert "Demo" in markdown and "0.3 mol/L" in html
    assert "<script" not in html
    app.run()
    assert len(app.get("download_button")) == 1

    ua = next(field for field in app.number_input if field.label.startswith("UA"))
    ua.set_value(0.0).run()
    assert not app.get("download_button")
    assert app.session_state["safety_report"].overall_status == "CRITICAL"


def test_solver_failure_and_recovery(monkeypatch):
    def fail(params):
        raise RuntimeError("Failed to converge")

    app = AppTest.from_file(str(APP), default_timeout=20).run()
    with monkeypatch.context() as patch:
        patch.setattr(tab_simulation, "run_simulation_cached", fail)
        app.run()
        assert "Failed to converge" in app.error[0].value
        assert "result" not in app.session_state
        assert not app.get("download_button")

    app.run()
    assert not app.error and not app.exception
    assert app.session_state["result"].solver_success


def test_invalid_yaml_and_recovery(monkeypatch):
    def invalid_config():
        raise ValueError("Invalid jacket settings")

    with monkeypatch.context() as patch:
        patch.setattr(sidebar, "load_config", invalid_config)
        app = AppTest.from_file(str(APP), default_timeout=20).run()
        assert "Invalid jacket settings" in app.error[0].value
        assert not app.exception

    app.run()
    assert not app.error and not app.exception
    assert len(app.tabs) == 4
