"""
reactwin/simulation/solver.py
──────────────────────────────
ODE solver wrapper using scipy.solve_ivp.

Uses the Radau method (implicit Runge–Kutta) which is well-suited for
stiff systems that arise in thermally-coupled reaction kinetics.

Stiffness origin:
    The exponential temperature dependence of Arrhenius kinetics combined
    with the heat generation / removal feedback creates widely separated
    timescales — characteristic of stiff ODEs.  Radau handles this without
    requiring excessively small time steps.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.integrate import solve_ivp

from reactwin.simulation.balances import build_ode_system, compute_conversion, compute_heat_terms
from reactwin.simulation.kinetics import net_reaction_rate


@dataclass
class SimulationResult:
    """
    Container for ODE solver output and derived engineering quantities.

    All array attributes share the same length (n_points).
    """

    # --- Time axis ---
    time: np.ndarray = field(repr=False)            # [min]

    # --- Concentration profiles ---
    C_A: np.ndarray = field(repr=False)             # [mol/L]
    C_B: np.ndarray = field(repr=False)             # [mol/L]
    C_E: np.ndarray = field(repr=False)             # [mol/L]
    C_W: np.ndarray = field(repr=False)             # [mol/L]

    # --- Temperature profile ---
    T: np.ndarray = field(repr=False)               # [K]

    # --- Derived quantities ---
    conversion: np.ndarray = field(repr=False)      # [-]
    r_net: np.ndarray = field(repr=False)           # [mol/(L·min)]
    Q_gen: np.ndarray = field(repr=False)           # [J/min]
    Q_rem: np.ndarray = field(repr=False)           # [J/min]

    # --- Scalar KPIs ---
    final_conversion: float = 0.0
    max_temperature: float = 0.0
    time_to_90pct: float | None = None              # [min] — None if not reached

    # --- Solver metadata ---
    solver_success: bool = True
    solver_message: str = ""
    n_func_evaluations: int = 0


def run_simulation(
    *,
    A_f: float,
    Ea_f: float,
    A_r: float,
    Ea_r: float,
    delta_H_rxn: float,
    C_A0: float,
    C_B0: float,
    C_E0: float,
    C_W0: float,
    T0: float,
    rho: float,
    Cp: float,
    volume: float,
    UA: float,
    T_jacket: float,
    catalyst_loading: float,
    catalyst_activity: float,
    t_end: float,
    n_points: int = 500,
    solver_method: str = "Radau",
    rtol: float = 1e-6,
    atol: float = 1e-8,
) -> SimulationResult:
    """
    Integrate the batch reactor ODEs and return a rich result object.

    Parameters
    ----------
    See ``reactwin/configs/default_reactor.yaml`` for parameter definitions.

    Returns
    -------
    SimulationResult
        Time-series data and derived KPIs.

    Raises
    ------
    RuntimeError
        If the ODE solver fails to converge.
    """
    rhs = build_ode_system(
        A_f=A_f, Ea_f=Ea_f, A_r=A_r, Ea_r=Ea_r,
        delta_H_rxn=delta_H_rxn,
        rho=rho, Cp=Cp, volume=volume,
        UA=UA, T_jacket=T_jacket,
        catalyst_loading=catalyst_loading,
        catalyst_activity=catalyst_activity,
    )

    y0 = [C_A0, C_B0, C_E0, C_W0, T0]
    t_eval = np.linspace(0.0, t_end, n_points)

    sol = solve_ivp(
        rhs,
        t_span=(0.0, t_end),
        y0=y0,
        method=solver_method,
        t_eval=t_eval,
        rtol=rtol,
        atol=atol,
        dense_output=False,
    )

    if not sol.success:
        raise RuntimeError(f"ODE solver failed: {sol.message}")

    # Unpack state variables
    C_A, C_B, C_E, C_W, T = sol.y

    # Clip concentrations to non-negative (numerical safety)
    C_A = np.maximum(C_A, 0.0)
    C_B = np.maximum(C_B, 0.0)
    C_E = np.maximum(C_E, 0.0)
    C_W = np.maximum(C_W, 0.0)

    # Conversion profile
    conversion: np.ndarray = np.asarray(compute_conversion(C_A, C_A0))

    # Net reaction rate profile
    r_net = np.array([
        net_reaction_rate(
            C_A[i], C_B[i], C_E[i], C_W[i], T[i],
            A_f, Ea_f, A_r, Ea_r, catalyst_loading, catalyst_activity,
        )[2]
        for i in range(len(sol.t))
    ])

    # Heat terms
    Q_gen, Q_rem = compute_heat_terms(r_net, T, delta_H_rxn, UA, T_jacket, volume)

    # KPIs
    final_conversion = float(conversion[-1])
    max_temperature = float(np.max(T))

    # Time to reach 90 % conversion
    idx_90 = np.where(conversion >= 0.90)[0]
    time_to_90pct = float(sol.t[idx_90[0]]) if len(idx_90) > 0 else None

    return SimulationResult(
        time=sol.t,
        C_A=C_A, C_B=C_B, C_E=C_E, C_W=C_W,
        T=T,
        conversion=conversion,
        r_net=r_net,
        Q_gen=Q_gen,
        Q_rem=Q_rem,
        final_conversion=final_conversion,
        max_temperature=max_temperature,
        time_to_90pct=time_to_90pct,
        solver_success=sol.success,
        solver_message=sol.message,
        n_func_evaluations=sol.nfev,
    )
