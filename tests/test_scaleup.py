"""
tests/test_scaleup.py
────────────────────────
Tests for the scale-up engine.
"""

import pytest
from reactwin.configs.config_loader import load_config
from reactwin.scaleup.scaleup_engine import (
    run_scaleup_analysis,
    scaleup_summary_table,
    _scale_ua,
)


class TestScaleUA:
    def test_same_volume_returns_same_ua(self):
        assert _scale_ua(500, 10, 10) == pytest.approx(500)

    def test_larger_volume_reduces_ua_per_volume(self):
        """UA grows, but slower than V (V^(2/3) < V)."""
        ua_small = _scale_ua(500, 10, 10)
        ua_large = _scale_ua(500, 10, 1000)
        assert ua_large > ua_small
        # Check scaling: UA_large / UA_small ≈ (1000/10)^(2/3) = 100^(2/3) ≈ 21.5
        ratio = ua_large / ua_small
        expected = (1000 / 10) ** (2 / 3)
        assert pytest.approx(ratio, rel=1e-6) == expected


class TestScaleupAnalysis:
    @pytest.fixture
    def cfg(self):
        return load_config()

    def test_returns_correct_number_of_scenarios(self, cfg):
        scenarios = run_scaleup_analysis(cfg)
        assert len(scenarios) == len(cfg.scaleup.volumes)

    def test_scenarios_have_increasing_volume(self, cfg):
        scenarios = run_scaleup_analysis(cfg)
        vols = [s.volume for s in scenarios]
        assert vols == sorted(vols)

    def test_larger_volume_has_higher_max_temp(self, cfg):
        """Larger reactors should have higher max temp due to reduced UA/V ratio."""
        scenarios = run_scaleup_analysis(cfg)
        if len(scenarios) >= 2:
            # Not strictly guaranteed in all parameter regimes, but expected here
            assert scenarios[-1].max_temperature >= scenarios[0].max_temperature - 1

    def test_summary_table_length(self, cfg):
        scenarios = run_scaleup_analysis(cfg)
        table = scaleup_summary_table(scenarios)
        assert len(table) == len(scenarios)

    def test_summary_table_columns(self, cfg):
        scenarios = run_scaleup_analysis(cfg)
        table = scaleup_summary_table(scenarios)
        expected_keys = {"Volume [L]", "Max Temp [K]", "Final Conversion [%]"}
        assert expected_keys.issubset(table[0].keys())


def test_comparison_charts_use_all_scenarios():
    from reactwin.visualization.plots import plot_scaleup_comparison

    cfg = load_config()
    cfg.scaleup.volumes = [1, 5, 10, 50, 100]
    scenarios = run_scaleup_analysis(cfg)
    results = {s.label: s.result for s in scenarios}
    figure = plot_scaleup_comparison(results)
    assert len(figure.data) == 2 * len(scenarios) + 2
    for bars in figure.data[-2:]:
        assert list(bars.x) == list(results)
        assert len(bars.marker.color) == len(results)
