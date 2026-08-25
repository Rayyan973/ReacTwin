"""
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

# gas constant [J/(mol·K)]
R_GAS: float = 8.314


def arrhenius_rate_constant(
    A: float,
    Ea: float,
    T: float,
) -> float:
    """Use Ea in J/mol and T in K. The rate constant has the same units as A."""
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
    """Return the uncatalysed ratio k_f / k_r at temperature T."""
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
    """Return forward, reverse and net rates in mol/(L·min)."""
    kf = forward_rate_constant(A_f, Ea_f, T)
    kr = reverse_rate_constant(A_r, Ea_r, T)

    # only the forward rate gets the catalyst factor
    cat_factor = 1.0 + catalyst_loading * catalyst_activity

    r_f = cat_factor * kf * max(C_A, 0.0) * max(C_B, 0.0)
    r_r = kr * max(C_E, 0.0) * max(C_W, 0.0)
    r_net = r_f - r_r

    return r_f, r_r, r_net
