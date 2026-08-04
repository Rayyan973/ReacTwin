"""
reactwin/configs/config_loader.py
──────────────────────────────────
Typed configuration system using Pydantic v2.

Loads YAML → validates → provides typed access throughout the package.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, model_validator


# ─── Sub-models ──────────────────────────────────────────────────────────────


class KineticsConfig(BaseModel):
    """Arrhenius kinetic parameters."""

    A_f: float = Field(gt=0, description="Forward pre-exponential factor [L/(mol·min)]")
    A_r: float = Field(gt=0, description="Reverse pre-exponential factor [L/(mol·min)]")
    Ea_f: float = Field(gt=0, description="Forward activation energy [J/mol]")
    Ea_r: float = Field(gt=0, description="Reverse activation energy [J/mol]")
    delta_H_rxn: float = Field(description="Heat of reaction [J/mol]; negative = exothermic")


class InitialConditionsConfig(BaseModel):
    """ODE initial state vector."""

    C_A0: float = Field(ge=0, description="Initial [A] [mol/L]")
    C_B0: float = Field(ge=0, description="Initial [B] [mol/L]")
    C_E0: float = Field(ge=0, description="Initial [Ester] [mol/L]")
    C_W0: float = Field(ge=0, description="Initial [Water] [mol/L]")
    T0: float = Field(gt=0, description="Initial temperature [K]")


class ReactorConfig(BaseModel):
    """Physical reactor parameters."""

    volume: float = Field(gt=0, description="Reactor volume [L]")
    catalyst_loading: float = Field(ge=0, description="Catalyst loading [kg/L]")
    catalyst_activity: float = Field(gt=0, description="Catalyst activity factor [-]")
    rho: float = Field(gt=0, description="Mixture density [g/L]")
    Cp: float = Field(gt=0, description="Mixture heat capacity [J/(g·K)]")


class JacketConfig(BaseModel):
    """Cooling jacket parameters."""

    T_jacket: float = Field(gt=0, description="Jacket temperature [K]")
    UA: float = Field(ge=0, description="Heat transfer coefficient × area [J/(min·K)]")


class SafetyConfig(BaseModel):
    """Safety envelope parameters."""

    T_max: float = Field(gt=0, description="Max allowable temperature [K]")
    X_min: float = Field(ge=0, le=1, description="Min acceptable conversion [-]")
    t_max_practical: float = Field(gt=0, description="Max practical batch time [min]")
    UA_min_sufficient: float = Field(ge=0, description="Min UA for adequate cooling [J/(min·K)]")


class SimulationConfig(BaseModel):
    """ODE solver settings."""

    t_end: float = Field(gt=0, description="Simulation end time [min]")
    n_points: int = Field(gt=1, description="Number of output time steps")
    solver_method: str = Field(description="scipy solve_ivp method")
    rtol: float = Field(gt=0, description="Relative tolerance")
    atol: float = Field(gt=0, description="Absolute tolerance")


class ScaleupConfig(BaseModel):
    """Scale-up scenario volumes."""

    volumes: list[float] = Field(description="Reactor volumes to compare [L]")

    @model_validator(mode="after")
    def at_least_two_volumes(self) -> "ScaleupConfig":
        if len(self.volumes) < 2:
            raise ValueError("scaleup.volumes must contain at least 2 entries")
        return self


class ReportConfig(BaseModel):
    """Report generation settings."""

    output_dir: str = Field(description="Directory for report output")
    include_plots: bool = Field(description="Include Plotly figures in report")
    author: str = Field(description="Report author name")


# ─── Root model ──────────────────────────────────────────────────────────────


class ReactorSimConfig(BaseModel):
    """
    Root configuration model.

    All sub-sections are validated on load; callers get typed access
    without defensive dict lookups throughout the codebase.
    """

    kinetics: KineticsConfig
    initial_conditions: InitialConditionsConfig
    reactor: ReactorConfig
    jacket: JacketConfig
    safety: SafetyConfig
    simulation: SimulationConfig
    scaleup: ScaleupConfig
    report: ReportConfig


# ─── Loader ──────────────────────────────────────────────────────────────────

_DEFAULT_CONFIG_PATH = Path(__file__).parent / "default_reactor.yaml"


def load_config(path: str | Path | None = None) -> ReactorSimConfig:
    """
    Load and validate a YAML configuration file.

    Parameters
    ----------
    path:
        Path to a YAML config file.  Defaults to the bundled
        ``default_reactor.yaml`` when ``None``.

    Returns
    -------
    ReactorSimConfig
        Fully validated, typed configuration object.

    Raises
    ------
    FileNotFoundError
        If the supplied path does not exist.
    pydantic.ValidationError
        If any field fails validation.
    """
    config_path = Path(path) if path else _DEFAULT_CONFIG_PATH

    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as fh:
        raw: dict[str, Any] = yaml.safe_load(fh)

    return ReactorSimConfig.model_validate(raw)


def config_to_dict(cfg: ReactorSimConfig) -> dict[str, Any]:
    """Serialise a config object back to a plain dict (for reports/display)."""
    return cfg.model_dump()
