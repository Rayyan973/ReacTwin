"""
Unit tests for Arrhenius kinetics module.
"""

import numpy as np
import pytest

from reactwin.simulation.kinetics import (
    R_GAS,
    arrhenius_rate_constant,
    equilibrium_constant,
    net_reaction_rate,
)


class TestArrheniusRateConstant:
    def test_returns_positive(self):
        k = arrhenius_rate_constant(A=1e7, Ea=60_000, T=350)
        assert k > 0

    def test_increases_with_temperature(self):
        k_low = arrhenius_rate_constant(1e7, 60_000, 300)
        k_high = arrhenius_rate_constant(1e7, 60_000, 400)
        assert k_high > k_low

    def test_known_value(self):
        """Manually verify A*exp(-Ea/RT)."""
        A, Ea, T = 1e7, 60_000, 350
        expected = A * np.exp(-Ea / (R_GAS * T))
        assert pytest.approx(arrhenius_rate_constant(A, Ea, T), rel=1e-9) == expected

    def test_high_temp_limit(self):
        """At very high T, k → A (exp factor → 1)."""
        k = arrhenius_rate_constant(1e7, 60_000, T=1e6)
        assert pytest.approx(k, rel=0.01) == 1e7


class TestEquilibriumConstant:
    def test_keq_positive(self):
        ratio = equilibrium_constant(1e7, 60_000, 1e5, 75_000, 350)
        assert ratio > 0

    def test_keq_increases_with_temperature_if_endothermic(self):
        """Higher Ea_f relative to Ea_r means Keq rises with T."""
        low = equilibrium_constant(1e7, 80_000, 1e5, 60_000, 300)
        high = equilibrium_constant(1e7, 80_000, 1e5, 60_000, 400)
        assert high > low


class TestNetReactionRate:
    _base = dict(
        A_f=1e7,
        Ea_f=60_000,
        A_r=1e5,
        Ea_r=75_000,
        catalyst_loading=0.0,
        catalyst_activity=1.0,
    )

    def test_net_rate_sign_at_zero_products(self):
        """When [E]=[W]=0 net rate equals forward rate (positive)."""
        r_f, r_r, r_net = net_reaction_rate(2.0, 2.0, 0.0, 0.0, 350, **self._base)
        assert r_f > 0
        assert r_r == pytest.approx(0.0)
        assert r_net == pytest.approx(r_f)

    def test_negative_concentrations_clipped(self):
        """Negative inputs should produce rate ≥ 0 (no unphysical negative rates)."""
        _, _, r_net = net_reaction_rate(-1.0, 2.0, 0.0, 0.0, 350, **self._base)
        assert r_net >= 0.0

    def test_catalyst_increases_forward_rate(self):
        """Catalyst loading must increase net rate when products are absent."""
        _, _, r_no_cat = net_reaction_rate(2.0, 2.0, 0.0, 0.0, 350, **self._base)
        _, _, r_cat = net_reaction_rate(
            2.0,
            2.0,
            0.0,
            0.0,
            350,
            A_f=1e7,
            Ea_f=60_000,
            A_r=1e5,
            Ea_r=75_000,
            catalyst_loading=0.1,
            catalyst_activity=1.0,
        )
        assert r_cat > r_no_cat

    def test_returns_three_values(self):
        result = net_reaction_rate(2.0, 2.0, 0.0, 0.0, 350, **self._base)
        assert len(result) == 3
