"""
tests/test_solver.py
──────────────────────
Integration and unit tests for the ODE solver.

Validates:
- Mass balance closure (atoms conserved)
- Monotonic conversion for irreversible limit
- Energy balance consistency
- Final-state KPIs
"""

import pytest
import numpy as np

from reactwin.simulation.solver import run_simulation, SimulationResult


@pytest.fixture
def base_params():
    return dict(
        A_f=1e7, Ea_f=60_000, A_r=1e5, Ea_r=75_000,
        delta_H_rxn=-50_000,
        C_A0=2.0, C_B0=2.0, C_E0=0.0, C_W0=0.0,
        T0=350.0,
        rho=900.0, Cp=2.0,
        volume=10.0,
        UA=500.0, T_jacket=300.0,
        catalyst_loading=0.05, catalyst_activity=1.0,
        t_end=120.0, n_points=300,
        solver_method="Radau", rtol=1e-6, atol=1e-8,
    )


class TestSolverConvergence:
    def test_solver_returns_result(self, base_params):
        result = run_simulation(**base_params)
        assert isinstance(result, SimulationResult)

    def test_solver_success(self, base_params):
        result = run_simulation(**base_params)
        assert result.solver_success is True

    def test_output_length(self, base_params):
        result = run_simulation(**base_params)
        assert len(result.time) == 300
        assert len(result.C_A) == 300

    def test_time_starts_at_zero(self, base_params):
        result = run_simulation(**base_params)
        assert result.time[0] == pytest.approx(0.0)

    def test_time_ends_at_t_end(self, base_params):
        result = run_simulation(**base_params)
        assert result.time[-1] == pytest.approx(120.0, rel=1e-3)


class TestMassBalance:
    def test_atom_balance_CA_plus_CE(self, base_params):
        """C_A + C_E should remain approximately constant (mol balance on A)."""
        r = run_simulation(**base_params)
        total = r.C_A + r.C_E
        assert np.allclose(total, base_params["C_A0"], atol=1e-4)

    def test_concentrations_non_negative(self, base_params):
        r = run_simulation(**base_params)
        assert np.all(r.C_A >= 0)
        assert np.all(r.C_B >= 0)
        assert np.all(r.C_E >= 0)
        assert np.all(r.C_W >= 0)

    def test_water_equals_ester(self, base_params):
        """Stoichiometry: C_E and C_W produced in equal amounts."""
        r = run_simulation(**base_params)
        assert np.allclose(r.C_E, r.C_W, atol=1e-4)

    def test_initial_conditions_preserved(self, base_params):
        r = run_simulation(**base_params)
        assert r.C_A[0] == pytest.approx(base_params["C_A0"], rel=1e-4)
        assert r.T[0] == pytest.approx(base_params["T0"], rel=1e-4)


class TestConversion:
    def test_conversion_between_0_and_1(self, base_params):
        r = run_simulation(**base_params)
        assert np.all((r.conversion >= 0) & (r.conversion <= 1))

    def test_conversion_increases_initially(self, base_params):
        """Conversion should be monotonically non-decreasing early in batch."""
        r = run_simulation(**base_params)
        # First 50 points should be non-decreasing
        assert np.all(np.diff(r.conversion[:50]) >= -1e-6)

    def test_final_conversion_matches_field(self, base_params):
        r = run_simulation(**base_params)
        assert r.final_conversion == pytest.approx(r.conversion[-1], rel=1e-6)


class TestEnergyBalance:
    def test_temperature_increases_from_exothermic(self, base_params):
        """Exothermic reaction with low UA should raise temperature."""
        params = {**base_params, "UA": 0.0}  # no cooling
        r = run_simulation(**params)
        assert r.max_temperature > params["T0"]

    def test_temperature_stays_bounded_with_good_cooling(self, base_params):
        """With very high UA, temperature should stay near jacket temp."""
        params = {**base_params, "UA": 1e6}
        r = run_simulation(**params)
        # Allow 5 K above T0 max
        assert r.max_temperature < params["T0"] + 5


class TestKPIs:
    def test_max_temperature_kpi(self, base_params):
        r = run_simulation(**base_params)
        assert r.max_temperature == pytest.approx(float(np.max(r.T)), rel=1e-9)

    def test_time_to_90pct_is_none_if_not_reached(self, base_params):
        """Very short simulation may not reach 90% conversion."""
        params = {**base_params, "t_end": 1.0, "n_points": 50}
        r = run_simulation(**params)
        # At 1 minute, unlikely to reach 90 %
        if r.final_conversion < 0.90:
            assert r.time_to_90pct is None
