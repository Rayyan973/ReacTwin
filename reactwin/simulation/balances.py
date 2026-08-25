"""
reactwin/simulation/balances.py
────────────────────────────────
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
from typing import Callable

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
    """
    Right-hand side of the four concentration ODEs.

    Returns
    -------
    tuple[float, float, float, float]
        (dC_A/dt, dC_B/dt, dC_E/dt, dC_W/dt) [mol/(L·min)]
    """
    _, _, r_net = net_reaction_rate(
        C_A, C_B, C_E, C_W, T,
        A_f, Ea_f, A_r, Ea_r,
        catalyst_loading, catalyst_activity,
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
    """
    Right-hand side of the energy balance ODE.

    Parameters
    ----------
    T           : float
        Reactor temperature [K].
    r_net       : float
        Net volumetric reaction rate [mol/(L·min)].
    delta_H_rxn : float
        Heat of reaction [J/mol] — negative for exothermic.
    rho         : float
        Mixture density [g/L].
    Cp          : float
        Mixture heat capacity [J/(g·K)].
    UA          : float
        Overall heat-transfer coefficient × area [J/(min·K)].
    T_jacket    : float
        Coolant temperature [K].

    Returns
    -------
    tuple[float, float, float]
        (dT/dt [K/min], Q_gen [J/(L·min)], Q_rem [J/(L·min)])

    Notes
    -----
    dT/dt = [Q_gen − Q_rem] / (ρ · V · Cp)
    Here we return per-unit-volume quantities; the caller supplies V separately.
    The factor of 1/(ρ · Cp) converts [J/(L·min)] → [K/min].
    """
    # Heat generated per unit volume [J/(L·min)] — positive when exothermic
    Q_gen_per_V = -delta_H_rxn * r_net  # note sign: −ΔHr is positive if exothermic

    # Heat removed per unit volume [J/(L·min)]
    # NOTE: UA/V gives the volumetric heat-removal coefficient
    # Passed as a per-unit-volume value; caller must divide UA by V
    Q_rem_per_V = UA * (T - T_jacket)   # [J/min] — divided by V by caller

    dT_dt = (Q_gen_per_V - Q_rem_per_V) / (rho * Cp)

    return dT_dt, Q_gen_per_V, Q_rem_per_V


def build_ode_system(
    *,
    A_f: float, Ea_f: float, A_r: float, Ea_r: float,
    delta_H_rxn: float,
    rho: float, Cp: float, volume: float,
    UA: float, T_jacket: float,
    catalyst_loading: float = 0.0,
    catalyst_activity: float = 1.0,
) -> Callable[[float, np.ndarray], list[float]]:
    """
    Factory function that returns a scipy-compatible ODE RHS callable.

    The returned function has signature ``f(t, y)`` where
    ``y = [C_A, C_B, C_E, C_W, T]``.

    Parameters
    ----------
    See module docstring for symbol definitions.

    Returns
    -------
    callable
        ODE right-hand-side function ``f(t, y) → dy/dt``.
    """
    # Pre-compute per-volume UA to avoid repeated division
    UA_per_V = UA / volume  # [J/(min·K·L)]

    def rhs(t: float, y: np.ndarray) -> list[float]:  # noqa: ARG001 (t unused but required)
        C_A, C_B, C_E, C_W, T = y

        _, _, r_net = net_reaction_rate(
            C_A, C_B, C_E, C_W, T,
            A_f, Ea_f, A_r, Ea_r,
            catalyst_loading, catalyst_activity,
        )

        dC_A = -r_net
        dC_B = -r_net
        dC_E = r_net
        dC_W = r_net

        Q_gen_per_V = -delta_H_rxn * r_net
        Q_rem_per_V = UA_per_V * (T - T_jacket)
        dT = (Q_gen_per_V - Q_rem_per_V) / (rho * Cp)

        return [dC_A, dC_B, dC_E, dC_W, dT]

    return rhs


def compute_conversion(C_A: float | np.ndarray, C_A0: float) -> float | np.ndarray:
    """
    Fractional conversion of reactant A.

    X_A = (C_A0 − C_A) / C_A0

    Parameters
    ----------
    C_A  : float or ndarray
        Current concentration of A [mol/L].
    C_A0 : float
        Initial concentration of A [mol/L].

    Returns
    -------
    float or ndarray
        Conversion X_A ∈ [0, 1].
    """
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
    """
    Post-process heat generation and removal over the simulation trajectory.

    Parameters
    ----------
    r_net_array : ndarray, shape (n,)
        Net reaction rate profile [mol/(L·min)].
    T_array     : ndarray, shape (n,)
        Temperature profile [K].
    delta_H_rxn : float
        Heat of reaction [J/mol].
    UA          : float
        Heat-transfer coefficient × area [J/(min·K)].
    T_jacket    : float
        Jacket temperature [K].
    volume      : float
        Reactor volume [L].

    Returns
    -------
    Q_gen : ndarray
        Heat generated [J/min].
    Q_rem : ndarray
        Heat removed by jacket [J/min].
    """
    Q_gen = -delta_H_rxn * r_net_array * volume
    Q_rem = UA * (T_array - T_jacket)
    return Q_gen, Q_rem
