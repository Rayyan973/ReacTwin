"""
tests/test_config.py
──────────────────────
Tests for configuration loading and validation.
"""

import pytest
from pydantic import ValidationError

from reactwin.configs.config_loader import load_config, ReactorSimConfig


class TestConfigLoading:
    def test_default_config_loads(self):
        cfg = load_config()
        assert isinstance(cfg, ReactorSimConfig)

    def test_kinetics_fields_positive(self):
        cfg = load_config()
        assert cfg.kinetics.A_f > 0
        assert cfg.kinetics.Ea_f > 0

    def test_simulation_t_end_positive(self):
        cfg = load_config()
        assert cfg.simulation.t_end > 0

    def test_safety_t_max_above_t0(self):
        cfg = load_config()
        assert cfg.safety.T_max > cfg.initial_conditions.T0

    def test_file_not_found_raises(self):
        with pytest.raises(FileNotFoundError):
            load_config("/nonexistent/path/config.yaml")

    def test_scaleup_has_multiple_volumes(self):
        cfg = load_config()
        assert len(cfg.scaleup.volumes) >= 2


@pytest.mark.parametrize("section,key,value", [
    ("initial_conditions", "C_A0", 0),
    ("jacket", "UA", float("inf")),
    ("jacket", "Ua", 45),
    ("simulation", "solver_method", "radau"),
    ("scaleup", "volumes", [10, -5]),
    ("scaleup", "volumes", [10, 10]),
])
def test_bad_config(section, key, value):
    data = load_config().model_dump()
    data[section][key] = value

    with pytest.raises(ValidationError):
        ReactorSimConfig.model_validate(data)
