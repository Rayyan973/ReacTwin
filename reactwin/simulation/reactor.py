"""
reactwin/simulation/reactor.py
───────────────────────────────
High-level Reactor facade.

Provides a single clean interface that the Streamlit app and other
callers use — they pass a ``ReactorSimConfig`` and receive a
``SimulationResult`` without touching solver internals.
"""

from __future__ import annotations

from reactwin.configs.config_loader import ReactorSimConfig
from reactwin.simulation.solver import SimulationResult, run_simulation


class BatchReactor:
    """
    Facade over the ODE simulation layer.

    Responsibilities:
    - Accept a typed config object.
    - Allow per-run parameter overrides (for sensitivity studies / scale-up).
    - Delegate numerical integration to ``run_simulation``.
    - Return a ``SimulationResult``.

    Design note:
        Using a class (vs a plain function) enables future extension such as
        state persistence, multi-run history, or Bayesian parameter estimation
        without changing the public API.
    """

    def __init__(self, config: ReactorSimConfig) -> None:
        self._cfg = config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, overrides: dict | None = None) -> SimulationResult:
        """
        Execute the batch reactor simulation.

        Parameters
        ----------
        overrides : dict, optional
            Flat dictionary of parameter overrides.  Keys must match
            argument names accepted by ``run_simulation``.  Useful for
            sensitivity analysis and scale-up without modifying the config.

        Returns
        -------
        SimulationResult
        """
        params = self._build_params()
        if overrides:
            params.update(overrides)
        return run_simulation(**params)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_params(self) -> dict:
        """Flatten config into a keyword-argument dict for run_simulation."""
        cfg = self._cfg
        return {
            # Kinetics
            "A_f": cfg.kinetics.A_f,
            "Ea_f": cfg.kinetics.Ea_f,
            "A_r": cfg.kinetics.A_r,
            "Ea_r": cfg.kinetics.Ea_r,
            "delta_H_rxn": cfg.kinetics.delta_H_rxn,
            # Initial conditions
            "C_A0": cfg.initial_conditions.C_A0,
            "C_B0": cfg.initial_conditions.C_B0,
            "C_E0": cfg.initial_conditions.C_E0,
            "C_W0": cfg.initial_conditions.C_W0,
            "T0": cfg.initial_conditions.T0,
            # Reactor
            "rho": cfg.reactor.rho,
            "Cp": cfg.reactor.Cp,
            "volume": cfg.reactor.volume,
            "catalyst_loading": cfg.reactor.catalyst_loading,
            "catalyst_activity": cfg.reactor.catalyst_activity,
            # Jacket
            "UA": cfg.jacket.UA,
            "T_jacket": cfg.jacket.T_jacket,
            # Simulation
            "t_end": cfg.simulation.t_end,
            "n_points": cfg.simulation.n_points,
            "solver_method": cfg.simulation.solver_method,
            "rtol": cfg.simulation.rtol,
            "atol": cfg.simulation.atol,
        }
