"""
High-level Reactor facade.

Provides a single clean interface that the Streamlit app and other
callers use — they pass a ``ReactorSimConfig`` and receive a
``SimulationResult`` without touching solver internals.
"""

from __future__ import annotations

from reactwin.configs.config_loader import ReactorSimConfig
from reactwin.simulation.solver import SimulationResult, run_simulation


class BatchReactor:
    """Run batches with the same starting configuration."""

    def __init__(self, config: ReactorSimConfig) -> None:
        self._cfg = config

    def run(self, overrides: dict | None = None) -> SimulationResult:
        """Override individual solver inputs for this run only."""
        params = self._build_params()
        if overrides:
            params.update(overrides)
        return run_simulation(**params)

    def _build_params(self) -> dict:
        """Flatten config into a keyword-argument dict for run_simulation."""
        cfg = self._cfg
        params = {}
        for section in (
            cfg.kinetics,
            cfg.initial_conditions,
            cfg.reactor,
            cfg.jacket,
            cfg.simulation,
        ):
            params.update(section.model_dump())
        return params
