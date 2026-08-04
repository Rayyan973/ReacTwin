"""
reactwin/scaleup/scaleup_engine.py
────────────────────────────────────
Scale-up analysis for the batch esterification reactor.

Engineering background:
    When a batch reactor is scaled up (increasing V), the volume-to-surface-area
    ratio (V/A_surface) increases with the cube root of volume for geometrically
    similar vessels.  The volumetric heat generation scales linearly with V
    (more moles reacting), but the heat removal capacity depends on the heat
    transfer area, which scales only with V^(2/3).

    Consequence:
        At large scale, Q_gen increases faster than Q_rem, causing:
          1. Higher peak temperatures (thermal runaway risk)
          2. Longer batch times (slower approach to equilibrium at higher T)
          3. Greater jacket cooling demand

    Scale-up factor for UA:
        UA_scaled = UA_base × (V_scaled / V_base)^(2/3)

    This module computes simulations across multiple volumes and returns
    structured comparison data for the dashboard and reports.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from reactwin.configs.config_loader import ReactorSimConfig
from reactwin.simulation.reactor import BatchReactor
from reactwin.simulation.solver import SimulationResult


@dataclass
class ScaleupScenario:
    """Results for a single scale-up volume."""

    volume: float                           # [L]
    label: str                              # e.g. "10 L"
    result: SimulationResult
    ua_scaled: float                        # [J/(min·K)] — scaled UA
    max_temperature: float = field(init=False)
    final_conversion: float = field(init=False)
    time_to_90pct: float | None = field(init=False)
    peak_q_gen: float = field(init=False)   # [J/min]
    peak_q_rem: float = field(init=False)   # [J/min]

    def __post_init__(self) -> None:
        self.max_temperature = self.result.max_temperature
        self.final_conversion = self.result.final_conversion
        self.time_to_90pct = self.result.time_to_90pct
        self.peak_q_gen = float(np.max(self.result.Q_gen))
        self.peak_q_rem = float(np.max(self.result.Q_rem))


def _scale_ua(ua_base: float, v_base: float, v_scaled: float) -> float:
    """
    Scale heat-transfer coefficient × area using geometric similarity.

    UA ∝ A_surface ∝ V^(2/3)

    Parameters
    ----------
    ua_base   : float
        Baseline UA [J/(min·K)].
    v_base    : float
        Baseline volume [L].
    v_scaled  : float
        Target volume [L].

    Returns
    -------
    float
        Scaled UA [J/(min·K)].
    """
    return ua_base * (v_scaled / v_base) ** (2 / 3)


def run_scaleup_analysis(config: ReactorSimConfig) -> list[ScaleupScenario]:
    """
    Run batch reactor simulation at each scale-up volume.

    Parameters
    ----------
    config : ReactorSimConfig
        Base configuration (V = config.reactor.volume is the reference).

    Returns
    -------
    list[ScaleupScenario]
        One scenario per volume in config.scaleup.volumes.
    """
    reactor = BatchReactor(config)
    v_base = config.reactor.volume
    ua_base = config.jacket.UA

    scenarios: list[ScaleupScenario] = []

    for vol in config.scaleup.volumes:
        ua_scaled = _scale_ua(ua_base, v_base, vol)
        label = f"{int(vol)} L" if vol == int(vol) else f"{vol} L"

        result = reactor.run(overrides={
            "volume": vol,
            "UA": ua_scaled,
        })

        scenarios.append(ScaleupScenario(
            volume=vol,
            label=label,
            result=result,
            ua_scaled=ua_scaled,
        ))

    return scenarios


def scaleup_summary_table(scenarios: list[ScaleupScenario]) -> list[dict]:
    """
    Build a list-of-dicts suitable for a Pandas DataFrame or Streamlit table.

    Returns
    -------
    list[dict]
        Each dict contains KPIs for one scale-up scenario.
    """
    rows = []
    for s in scenarios:
        rows.append({
            "Volume [L]": s.volume,
            "UA [J/(min·K)]": round(s.ua_scaled, 1),
            "Max Temp [K]": round(s.max_temperature, 2),
            "Final Conversion [%]": round(s.final_conversion * 100, 2),
            "Time to 90% [min]": round(s.time_to_90pct, 1) if s.time_to_90pct else "Not reached",
            "Peak Q_gen [J/min]": round(s.peak_q_gen, 0),
            "Peak Q_rem [J/min]": round(s.peak_q_rem, 0),
        })
    return rows


def scaleup_explanation() -> str:
    """
    Return a concise engineering explanation of scale-up thermal behaviour.
    """
    return (
        "**Why does scale-up affect thermal behaviour?**\n\n"
        "For geometrically similar vessels, reactor volume scales with the cube of "
        "linear dimension (*V ∝ L³*), while heat-transfer area scales with the "
        "square (*A ∝ L²*).  Therefore the **volume-to-area ratio V/A ∝ L** "
        "increases with scale.\n\n"
        "| Scale-up effect | Cause |\n"
        "|---|---|\n"
        "| Higher peak temperature | Q_gen ∝ V grows faster than Q_rem ∝ V^(2/3) |\n"
        "| Greater cooling demand | UA must compensate for reduced surface/volume ratio |\n"
        "| Possible longer batch time | Less effective heat removal slows equilibrium approach |\n"
        "| Thermal runaway risk | Insufficient UA at large scale can cause T runaway |\n\n"
        "ReacTwin scales UA as **UA_scaled = UA_base × (V_scaled/V_base)^(2/3)** "
        "to model realistic industrial heat-transfer constraints."
    )
