"""
Coupled mass and energy balance ODEs for a batch esterification reactor.

Mass Balances (batch, well-mixed, liquid-phase):
    dC_A/dt = −r_net
    dC_B/dt = −r_net
    dC_E/dt = +r_net
    dC_W/dt = +r_net

Energy Balance:
    ρ·V·Cp · dT/dt = (−ΔH_rxn) · r_net · V − UA·(T − T_j)

Where:
    ρ    = mixture density [g/L]
    Cp   = heat capacity   [J/(g·K)]
    V    = reactor volume  [L]
    ΔHr  = heat of reaction [J/mol]  (negative for exothermic)
    UA   = overall heat transfer coefficient × area [J/(min·K)]
    T_j  = jacket temperature [K]

Heat Generation:
    Q_gen = −ΔH_rxn · r_net · V   [J/min]  (positive when exothermic)

Heat Removal:
    Q_rem = UA · (T − T_j)          [J/min]  (positive when T > T_j)

Engineering assumptions:
    1. Constant mixture density and heat capacity (incompressible liquid).
    2. Perfectly mixed batch reactor (no spatial gradients).
    3. Jacket temperature is constant (large coolant flow rate).
    4. Heat losses to surroundings are negligible vs jacket duty.
    5. Volume is constant (no evaporation/condensation).
    6. Concentrations cannot go negative (enforced via rate clipping).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from reactwin.simulation.kinetics import net_reaction_rate


def mass_balance_rhs(
    C_A: float,
    C_B: float,
    C_E: float,
    C_W: float,
    T: float,
    A_f: float,
    Ea_f: float,
    A_r: float,
    Ea_r: float,
    catalyst_loading: float,
    catalyst_activity: float,
) -> tuple[float, float, float, float]:
    """Return the four concentration derivatives in mol/(L·min)."""
    _, _, r_net = net_reaction_rate(
        C_A,
        C_B,
        C_E,
        C_W,
        T,
        A_f,
        Ea_f,
        A_r,
        Ea_r,
        catalyst_loading,
        catalyst_activity,
    )
    return -r_net, -r_net, r_net, r_net


def energy_balance_rhs(
    T: float,
    r_net: float,
    delta_H_rxn: float,
    rho: float,
    Cp: float,
    UA: float,
    T_jacket: float,
) -> tuple[float, float, float]:
    """Return dT/dt in K/min and both heat duties in J/(L·min). Pass UA per litre."""
    # the caller already divided UA by the reactor volume
    generated = -delta_H_rxn * r_net
    removed = UA * (T - T_jacket)
    temp_rate = (generated - removed) / (rho * Cp)
    return temp_rate, generated, removed


def build_ode_system(
    *,
    A_f: float,
    Ea_f: float,
    A_r: float,
    Ea_r: float,
    delta_H_rxn: float,
    rho: float,
    Cp: float,
    volume: float,
    UA: float,
    T_jacket: float,
    catalyst_loading: float = 0.0,
    catalyst_activity: float = 1.0,
) -> Callable[[float, np.ndarray], list[float]]:
    """Build the SciPy derivative for [acid, alcohol, ester, water, temperature]."""
    ua_per_litre = UA / volume  # [J/(min·K·L)]

    def rhs(t: float, y: np.ndarray) -> list[float]:
        C_A, C_B, C_E, C_W, T = y

        _, _, r_net = net_reaction_rate(
            C_A,
            C_B,
            C_E,
            C_W,
            T,
            A_f,
            Ea_f,
            A_r,
            Ea_r,
            catalyst_loading,
            catalyst_activity,
        )

        temp_rate, _, _ = energy_balance_rhs(T, r_net, delta_H_rxn, rho, Cp, ua_per_litre, T_jacket)
        return [-r_net, -r_net, r_net, r_net, temp_rate]

    return rhs


def compute_conversion(C_A: float | np.ndarray, C_A0: float) -> float | np.ndarray:
    """Fraction of the original acid consumed, clipped to [0, 1]."""
    if not np.isfinite(C_A0) or C_A0 <= 0:
        raise ValueError("Initial acid concentration must be positive and finite")
    return np.clip((C_A0 - C_A) / C_A0, 0.0, 1.0)


def compute_heat_terms(
    r_net_array: np.ndarray,
    T_array: np.ndarray,
    delta_H_rxn: float,
    UA: float,
    T_jacket: float,
    volume: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Return total heat generation and jacket removal in J/min."""
    Q_gen = -delta_H_rxn * r_net_array * volume
    Q_rem = UA * (T_array - T_jacket)
    return Q_gen, Q_rem
