"""
reactwin/simulation/kinetics.py
────────────────────────────────
Arrhenius kinetics for a reversible esterification reaction.

Reaction (A + B ⇌ Ester + Water):
    A  = acid (e.g. acetic acid)
    B  = alcohol (e.g. ethanol)
    E  = ester  (e.g. ethyl acetate)
    W  = water

Rate law:
    r_net = r_f − r_r
    r_f   = k_f(T) · [A] · [B]       [mol/(L·min)]
    r_r   = k_r(T) · [E] · [W]       [mol/(L·min)]

Arrhenius equation:
    k(T) = A · exp(−Ea / (R·T))
    R    = 8.314 J/(mol·K)

Engineering assumptions:
    1. Ideal liquid-phase mixture; activity coefficients = 1.
    2. Elementary rate law (second-order forward and reverse).
    3. Catalyst scales the forward rate by a constant activity factor.
    4. Temperature dependence captured via Arrhenius only (no pressure effects).
    5. Units: concentration [mol/L], time [min], temperature [K].
"""

from __future__ import annotations

import numpy as np

# Universal gas constant [J/(mol·K)]
R_GAS: float = 8.314


def arrhenius_rate_constant(
    A: float,
    Ea: float,
    T: float,
) -> float:
    """
    Compute Arrhenius rate constant.

    Parameters
    ----------
    A  : float
        Pre-exponential factor [same units as desired k].
    Ea : float
        Activation energy [J/mol].
    T  : float
        Temperature [K].

    Returns
    -------
    float
        Rate constant k(T).
    """
    return A * np.exp(-Ea / (R_GAS * T))


def forward_rate_constant(A_f: float, Ea_f: float, T: float) -> float:
    """Forward rate constant k_f(T) [L/(mol·min)]."""
    return arrhenius_rate_constant(A_f, Ea_f, T)


def reverse_rate_constant(A_r: float, Ea_r: float, T: float) -> float:
    """Reverse rate constant k_r(T) [L/(mol·min)]."""
    return arrhenius_rate_constant(A_r, Ea_r, T)


def equilibrium_constant(
    A_f: float,
    Ea_f: float,
    A_r: float,
    Ea_r: float,
    T: float,
) -> float:
    """
    Thermodynamic equilibrium constant Keq = k_f / k_r.

    Parameters
    ----------
    A_f, Ea_f : float
        Forward Arrhenius parameters.
    A_r, Ea_r : float
        Reverse Arrhenius parameters.
    T          : float
        Temperature [K].

    Returns
    -------
    float
        Dimensionless equilibrium constant Keq [-].
    """
    kf = forward_rate_constant(A_f, Ea_f, T)
    kr = reverse_rate_constant(A_r, Ea_r, T)
    return kf / kr


def net_reaction_rate(
    C_A: float,
    C_B: float,
    C_E: float,
    C_W: float,
    T: float,
    A_f: float,
    Ea_f: float,
    A_r: float,
    Ea_r: float,
    catalyst_loading: float = 0.0,
    catalyst_activity: float = 1.0,
) -> tuple[float, float, float]:
    """
    Compute forward, reverse, and net reaction rates.

    The catalyst loading (kg/L) scales the forward rate; this is a
    simplified Langmuir–Hinshelwood-style approximation where the acid
    catalyst increases reaction frequency proportionally.

    Parameters
    ----------
    C_A, C_B, C_E, C_W : float
        Molar concentrations [mol/L].
    T                   : float
        Reactor temperature [K].
    A_f, Ea_f           : float
        Forward Arrhenius parameters.
    A_r, Ea_r           : float
        Reverse Arrhenius parameters.
    catalyst_loading    : float
        Catalyst concentration [kg/L]; used as a multiplier enhancement.
    catalyst_activity   : float
        Dimensionless activity factor (default 1.0 = no correction).

    Returns
    -------
    tuple[float, float, float]
        (r_forward, r_reverse, r_net)  all in [mol/(L·min)].
    """
    kf = forward_rate_constant(A_f, Ea_f, T)
    kr = reverse_rate_constant(A_r, Ea_r, T)

    # Catalyst enhancement: simple linear scale on forward rate
    cat_factor = 1.0 + catalyst_loading * catalyst_activity

    r_f = cat_factor * kf * max(C_A, 0.0) * max(C_B, 0.0)
    r_r = kr * max(C_E, 0.0) * max(C_W, 0.0)
    r_net = r_f - r_r

    return r_f, r_r, r_net
