"""
Tests for the safety monitor.
"""

import pytest

from reactwin.configs.config_loader import SafetyConfig
from reactwin.safety.safety_monitor import SafetyMonitor, SafetyReport, Severity
from reactwin.simulation.solver import run_simulation


@pytest.fixture
def base_result():
    return run_simulation(
        A_f=1e7,
        Ea_f=60_000,
        A_r=1e5,
        Ea_r=75_000,
        delta_H_rxn=-50_000,
        C_A0=2.0,
        C_B0=2.0,
        C_E0=0.0,
        C_W0=0.0,
        T0=350.0,
        rho=900.0,
        Cp=2.0,
        volume=10.0,
        UA=500.0,
        T_jacket=300.0,
        catalyst_loading=0.05,
        catalyst_activity=1.0,
        t_end=120.0,
        n_points=200,
        solver_method="Radau",
        rtol=1e-6,
        atol=1e-8,
    )


@pytest.fixture
def safe_cfg():
    # keep the configured limits out of the way
    return SafetyConfig(T_max=600.0, X_min=0.1, t_max_practical=500.0, UA_min_sufficient=10.0)


@pytest.fixture
def strict_cfg():
    return SafetyConfig(T_max=310.0, X_min=0.99, t_max_practical=10.0, UA_min_sufficient=10000.0)


class TestSafetyMonitor:
    def test_returns_safety_report(self, base_result, safe_cfg):
        monitor = SafetyMonitor(safe_cfg)
        report = monitor.evaluate(base_result, UA=500, T_jacket=300, t_end=120)
        assert isinstance(report, SafetyReport)

    def test_safe_scenario_returns_safe(self):
        """When all checks produce only INFO severity, overall_status must be SAFE."""
        from reactwin.safety.safety_monitor import SafetyReport, SafetyWarning, Severity

        report = SafetyReport()
        report.add(
            SafetyWarning(
                code="T-OK",
                severity=Severity.INFO,
                parameter="Temperature",
                observed="350 K",
                limit="500 K",
                cause="OK",
                consequence="None",
                action="Monitor",
            )
        )
        report.add(
            SafetyWarning(
                code="COOLING-OK",
                severity=Severity.INFO,
                parameter="Cooling",
                observed="Q_rem > Q_gen",
                limit="-",
                cause="OK",
                consequence="None",
                action="Monitor",
            )
        )
        assert report.overall_status == "SAFE"
        assert report.is_safe is True

    def test_strict_limits_trigger_warnings(self, base_result, strict_cfg):
        monitor = SafetyMonitor(strict_cfg)
        report = monitor.evaluate(base_result, UA=500, T_jacket=300, t_end=120)
        assert report.critical_count + report.warning_count > 0

    def test_low_ua_triggers_critical(self, base_result):
        cfg = SafetyConfig(T_max=500, X_min=0.3, t_max_practical=300, UA_min_sufficient=5000.0)
        monitor = SafetyMonitor(cfg)
        report = monitor.evaluate(base_result, UA=500, T_jacket=300, t_end=120)
        codes = [w.code for w in report.warnings]
        assert "UA-LOW-CRIT" in codes

    def test_warnings_have_all_required_fields(self, base_result, strict_cfg):
        monitor = SafetyMonitor(strict_cfg)
        report = monitor.evaluate(base_result, UA=500, T_jacket=300, t_end=120)
        for w in report.warnings:
            assert w.cause
            assert w.consequence
            assert w.action
            assert w.severity in (Severity.INFO, Severity.WARNING, Severity.CRITICAL)

    def test_report_is_safe_flag(self, base_result, safe_cfg):
        monitor = SafetyMonitor(safe_cfg)
        report = monitor.evaluate(base_result, UA=500, T_jacket=300, t_end=120)
        if report.critical_count > 0 or report.warning_count > 0:
            assert not report.is_safe
        else:
            assert report.is_safe


def test_cooling_compares_heat_at_the_same_time(base_result, safe_cfg):
    base_result.Q_gen[:] = 10
    base_result.Q_rem[:] = 12
    base_result.Q_rem[5] = 8

    report = SafetyMonitor(safe_cfg).evaluate(base_result, UA=500, T_jacket=300, t_end=120)
    assert "COOLING-DEFICIT" in [w.code for w in report.warnings]
