"""
reactwin/safety/safety_monitor.py
───────────────────────────────────
Real-time safety evaluation for the batch reactor.

The safety monitor evaluates operating conditions against defined limits
and generates structured warnings with cause, consequence, and recommended
engineering action — modelled after HAZOP methodology.

Warning severity levels:
    - INFO    : Advisory, no immediate action required
    - WARNING : Elevated concern, corrective action recommended
    - CRITICAL: Unsafe condition, process intervention required
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np

from reactwin.configs.config_loader import SafetyConfig
from reactwin.simulation.solver import SimulationResult


class Severity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass
class SafetyWarning:
    """
    Structured safety warning following HAZOP convention.

    Attributes
    ----------
    code        : str
        Short identifier for the warning type.
    severity    : Severity
        INFO / WARNING / CRITICAL.
    parameter   : str
        Engineering parameter that triggered the warning.
    observed    : float | str
        Observed value.
    limit       : float | str
        Allowable limit.
    cause       : str
        Physical reason for the deviation.
    consequence : str
        Potential engineering consequence.
    action      : str
        Recommended corrective action.
    """

    code: str
    severity: Severity
    parameter: str
    observed: float | str
    limit: float | str
    cause: str
    consequence: str
    action: str

    @property
    def emoji(self) -> str:
        return {"INFO": "ℹ️", "WARNING": "⚠️", "CRITICAL": "🚨"}[self.severity]

    @property
    def color(self) -> str:
        return {"INFO": "#58a6ff", "WARNING": "#f0883e", "CRITICAL": "#f85149"}[self.severity]


@dataclass
class SafetyReport:
    """Aggregated safety assessment for a completed simulation."""

    warnings: list[SafetyWarning] = field(default_factory=list)
    is_safe: bool = True

    def add(self, warning: SafetyWarning) -> None:
        self.warnings.append(warning)
        if warning.severity in (Severity.WARNING, Severity.CRITICAL):
            self.is_safe = False

    @property
    def critical_count(self) -> int:
        return sum(1 for w in self.warnings if w.severity == Severity.CRITICAL)

    @property
    def warning_count(self) -> int:
        return sum(1 for w in self.warnings if w.severity == Severity.WARNING)

    @property
    def overall_status(self) -> str:
        if self.critical_count > 0:
            return "CRITICAL"
        if self.warning_count > 0:
            return "WARNING"
        return "SAFE"


class SafetyMonitor:
    """
    Evaluates a SimulationResult against a SafetyConfig.

    Usage::

        monitor = SafetyMonitor(safety_cfg)
        report = monitor.evaluate(result, UA=500, T_jacket=300)
    """

    def __init__(self, safety_cfg: SafetyConfig) -> None:
        self._cfg = safety_cfg

    def evaluate(
        self,
        result: SimulationResult,
        UA: float,
        T_jacket: float,
        t_end: float,
    ) -> SafetyReport:
        """
        Run all safety checks and return an aggregated report.

        Parameters
        ----------
        result   : SimulationResult
        UA       : float — overall heat transfer coefficient × area [J/(min·K)]
        T_jacket : float — jacket coolant temperature [K]
        t_end    : float — simulation duration [min]

        Returns
        -------
        SafetyReport
        """
        report = SafetyReport()

        self._check_temperature(result, report)
        self._check_cooling_adequacy(result, UA, T_jacket, report)
        self._check_conversion(result, t_end, report)
        self._check_reaction_time(result, t_end, report)

        return report

    # ── Individual checks ──────────────────────────────────────────────────

    def _check_temperature(self, result: SimulationResult, report: SafetyReport) -> None:
        """Check if reactor temperature ever exceeded the safe limit."""
        T_max_obs = result.max_temperature
        T_limit = self._cfg.T_max
        margin = T_limit - T_max_obs

        if T_max_obs > T_limit:
            report.add(SafetyWarning(
                code="T-HIGH-CRIT",
                severity=Severity.CRITICAL,
                parameter="Reactor Temperature",
                observed=f"{T_max_obs:.2f} K",
                limit=f"{T_limit:.2f} K",
                cause=(
                    "Exothermic heat generation exceeded the cooling jacket's "
                    "heat-removal capacity, driving the reactor above the maximum "
                    "allowable temperature."
                ),
                consequence=(
                    "Risk of thermal runaway, equipment damage, decomposition of "
                    "reactants or products, pressure build-up, and potential "
                    "vessel failure."
                ),
                action=(
                    "Immediately increase UA (improve heat-transfer area or "
                    "coefficients), reduce feed ratio or catalyst loading, lower "
                    "initial temperature, or reduce jacket temperature.  "
                    "Consider a semi-batch dosing strategy."
                ),
            ))
        elif margin < 10:
            report.add(SafetyWarning(
                code="T-HIGH-WARN",
                severity=Severity.WARNING,
                parameter="Reactor Temperature",
                observed=f"{T_max_obs:.2f} K",
                limit=f"{T_limit:.2f} K",
                cause="Temperature is within 10 K of the maximum allowable limit.",
                consequence="Small perturbations could breach the safety envelope.",
                action=(
                    "Review UA adequacy and consider adding thermal margin by "
                    "reducing initial temperature or catalyst loading."
                ),
            ))
        else:
            report.add(SafetyWarning(
                code="T-OK",
                severity=Severity.INFO,
                parameter="Reactor Temperature",
                observed=f"{T_max_obs:.2f} K",
                limit=f"{T_limit:.2f} K",
                cause="Temperature within safe operating envelope.",
                consequence="No thermal risk identified.",
                action="Continue monitoring; reassess at scale.",
            ))

    def _check_cooling_adequacy(
        self,
        result: SimulationResult,
        UA: float,
        T_jacket: float,
        report: SafetyReport,
    ) -> None:
        """Check if the cooling jacket can handle peak heat generation."""
        UA_limit = self._cfg.UA_min_sufficient
        peak_q_gen = float(np.max(result.Q_gen))
        peak_q_rem = float(np.max(result.Q_rem))
        deficit = peak_q_gen - peak_q_rem

        if UA < UA_limit:
            report.add(SafetyWarning(
                code="UA-LOW-CRIT",
                severity=Severity.CRITICAL,
                parameter="Heat Transfer Coefficient UA",
                observed=f"{UA:.1f} J/(min·K)",
                limit=f"{UA_limit:.1f} J/(min·K)",
                cause=(
                    "The overall heat-transfer coefficient UA is below the "
                    "minimum required to maintain controllable temperature."
                ),
                consequence=(
                    "Insufficient cooling will allow exothermic heat to accumulate, "
                    "raising reactor temperature uncontrollably."
                ),
                action=(
                    "Increase jacket area, improve coolant flow, use internal coils, "
                    "or reduce reaction rate (lower catalyst loading / temperature)."
                ),
            ))
        elif deficit > 0:
            report.add(SafetyWarning(
                code="COOLING-DEFICIT",
                severity=Severity.WARNING,
                parameter="Cooling Balance",
                observed=f"Q_gen_peak = {peak_q_gen:.0f} J/min",
                limit=f"Q_rem_peak = {peak_q_rem:.0f} J/min",
                cause="Peak heat generation exceeds peak cooling capacity.",
                consequence="Net heat accumulation during peak reaction; temperature rise.",
                action=(
                    "Evaluate whether the temperature rise is acceptable within safety limits. "
                    "If not, increase UA or reduce heat generation rate."
                ),
            ))
        else:
            report.add(SafetyWarning(
                code="COOLING-OK",
                severity=Severity.INFO,
                parameter="Cooling Balance",
                observed=f"Q_rem_peak = {peak_q_rem:.0f} J/min",
                limit=f"Q_gen_peak = {peak_q_gen:.0f} J/min",
                cause="Cooling capacity exceeds heat generation at all times.",
                consequence="No cooling deficit risk identified.",
                action="System is adequately cooled under current conditions.",
            ))

    def _check_conversion(
        self,
        result: SimulationResult,
        t_end: float,
        report: SafetyReport,
    ) -> None:
        """Check if final conversion meets the minimum specification."""
        X_final = result.final_conversion
        X_limit = self._cfg.X_min

        if X_final < X_limit * 0.5:
            report.add(SafetyWarning(
                code="X-CRIT-LOW",
                severity=Severity.CRITICAL,
                parameter="Final Conversion",
                observed=f"{X_final * 100:.1f}%",
                limit=f"{X_limit * 100:.1f}%",
                cause=(
                    "Conversion is severely below specification — less than 50 % "
                    "of the target.  This may indicate incorrect kinetic parameters, "
                    "excessive reverse reaction, or insufficient batch time."
                ),
                consequence=(
                    "Product yield too low for economic or quality specifications. "
                    "Significant unreacted feed will require recovery or disposal."
                ),
                action=(
                    "Review kinetic parameters (Ea_f, A_f), check equilibrium constant "
                    "at operating temperature, extend batch time, increase catalyst "
                    "loading, or consider water removal to shift equilibrium."
                ),
            ))
        elif X_final < X_limit:
            report.add(SafetyWarning(
                code="X-LOW-WARN",
                severity=Severity.WARNING,
                parameter="Final Conversion",
                observed=f"{X_final * 100:.1f}%",
                limit=f"{X_limit * 100:.1f}%",
                cause="Conversion did not reach the minimum specified target.",
                consequence="Reduced yield; may require additional batch time or post-processing.",
                action=(
                    "Extend simulation time, increase temperature (if safe), "
                    "or increase catalyst loading."
                ),
            ))
        else:
            report.add(SafetyWarning(
                code="X-OK",
                severity=Severity.INFO,
                parameter="Final Conversion",
                observed=f"{X_final * 100:.1f}%",
                limit=f"{X_limit * 100:.1f}%",
                cause="Conversion meets or exceeds the target specification.",
                consequence="Acceptable product yield.",
                action="No corrective action required.",
            ))

    def _check_reaction_time(
        self,
        result: SimulationResult,
        t_end: float,
        report: SafetyReport,
    ) -> None:
        """Check if batch duration is practical."""
        t_limit = self._cfg.t_max_practical
        t90 = result.time_to_90pct

        if t_end > t_limit:
            report.add(SafetyWarning(
                code="TIME-LONG",
                severity=Severity.WARNING,
                parameter="Batch Duration",
                observed=f"{t_end:.1f} min",
                limit=f"{t_limit:.1f} min",
                cause="Simulation time exceeds the practical batch duration limit.",
                consequence=(
                    "Long batch times reduce throughput and increase operating costs. "
                    "Risk of side reactions or product degradation."
                ),
                action=(
                    "Increase temperature (if thermally safe), increase catalyst "
                    "loading, or consider continuous processing."
                ),
            ))

        if t90 is None and result.final_conversion < 0.90:
            report.add(SafetyWarning(
                code="90PCT-NOT-REACHED",
                severity=Severity.WARNING,
                parameter="Time to 90% Conversion",
                observed="Not reached",
                limit=f"{t_end:.1f} min",
                cause="The reaction did not achieve 90 % conversion within the batch window.",
                consequence="Batch efficiency below target; lower product yield.",
                action="Extend batch time or increase kinetic driving force.",
            ))
