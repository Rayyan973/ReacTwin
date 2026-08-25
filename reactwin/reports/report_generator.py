"""
reactwin/reports/report_generator.py
──────────────────────────────────────
Simulation report generation in Markdown and HTML formats.

The report captures:
  - Simulation timestamp
  - Operating conditions (from config)
  - Engineering assumptions
  - Summary KPIs
  - Safety assessment
  - Embedded Plotly figures (as HTML)

Designed for export from the Streamlit dashboard.
"""

from __future__ import annotations

import base64
import io
from datetime import datetime
from pathlib import Path

import pandas as pd
from html import escape

import plotly.graph_objects as go
import plotly.io as pio

from reactwin.configs.config_loader import ReactorSimConfig
from reactwin.safety.safety_monitor import SafetyReport
from reactwin.simulation.solver import SimulationResult


# ─── Engineering assumptions text ─────────────────────────────────────────────

ENGINEERING_ASSUMPTIONS = """
### Engineering Assumptions

1. **Ideal liquid-phase mixture** — activity coefficients = 1; Raoult's Law applies.
2. **Elementary rate law** — second-order forward (`r_f = k_f·[A]·[B]`) and second-order reverse (`r_r = k_r·[E]·[W]`).
3. **Perfectly stirred batch reactor** (BSTR) — no spatial concentration or temperature gradients.
4. **Constant thermophysical properties** — density ρ and heat capacity C_p are independent of composition and temperature.
5. **Constant jacket temperature** — large coolant flow; jacket ΔT ≈ 0 across length.
6. **Negligible heat losses to surroundings** — only jacket heat removal is modelled.
7. **No phase change** — reaction occurs entirely in liquid phase; no evaporation.
8. **Catalyst as linear rate enhancer** — multiply the forward rate by 1 + loading × activity.
9. **ODE solver**: SciPy `solve_ivp` with the method and tolerance shown above.
""".strip()


# ─── Report builder ────────────────────────────────────────────────────────────


class ReportGenerator:
    """
    Builds a self-contained HTML simulation report.

    Parameters
    ----------
    config   : ReactorSimConfig
    result   : SimulationResult
    safety   : SafetyReport
    figures  : dict[str, go.Figure]
        Named Plotly figures to embed.
    """

    def __init__(
        self,
        config: ReactorSimConfig,
        result: SimulationResult,
        safety: SafetyReport,
        figures: dict[str, go.Figure] | None = None,
    ) -> None:
        self._cfg = config
        self._result = result
        self._safety = safety
        self._figures = figures or {}
        now = datetime.now()
        self._timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
        self.filename = now.strftime("reactwin_report_%Y%m%d_%H%M%S.html")

    # ── Public interface ──────────────────────────────────────────────────────

    def generate_markdown(self) -> str:
        """Return a Markdown string of the report."""
        sections = [
            self._md_header(),
            self._md_operating_conditions(),
            ENGINEERING_ASSUMPTIONS,
            self._md_kpis(),
            self._md_safety(),
        ]
        return "\n\n---\n\n".join(sections)

    def generate_html(self) -> str:
        """Return a complete HTML report with embedded Plotly figures."""
        md_body = self.generate_markdown()
        figures_html = self._figures_to_html()
        return _wrap_html(md_body, figures_html, self._timestamp)

    def save(self, output_path: str | Path | None = None) -> Path:
        """
        Save the HTML report to disk.

        Parameters
        ----------
        output_path : str or Path, optional
            If None, uses the path from config with a timestamped filename.

        Returns
        -------
        Path
            The path where the report was saved.
        """
        html = self.generate_html()
        if output_path is not None:
            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(html, encoding="utf-8")
            return path

        out_dir = Path(self._cfg.report.output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / self.filename
        #two exports can finish in the same second
        count = 0
        while True:
            try:
                with path.open("x", encoding="utf-8") as file:
                    file.write(html)
                return path
            except FileExistsError:
                count += 1
                path = out_dir / f"{Path(self.filename).stem}_{count}.html"

    # ── Private helpers ───────────────────────────────────────────────────────

    def _md_header(self) -> str:
        author = " ".join(self._cfg.report.author.splitlines())
        for char in r"\[]*_`":
            author = author.replace(char, "\\" + char)
        return (
            f"# ReacTwin Simulation Report\n\n"
            f"**Generated:** {self._timestamp}  \n"
            f"**Author:** {author}  \n"
            f"**Reaction:** A + B ⇌ Ester + Water (reversible batch esterification)\n\n"
            "Model checks only. These limits cannot establish plant safety.\n\n"
            f"**Safety Status:** {self._safety.overall_status}  \n"
            f"**Solver:** {self._cfg.simulation.solver_method} (rtol={self._cfg.simulation.rtol})"
        )

    def _md_operating_conditions(self) -> str:
        cfg = self._cfg
        rows = [
            ("Initial [A]", f"{cfg.initial_conditions.C_A0} mol/L"),
            ("Initial [B]", f"{cfg.initial_conditions.C_B0} mol/L"),
            ("Initial ester", f"{cfg.initial_conditions.C_E0} mol/L"),
            ("Initial water", f"{cfg.initial_conditions.C_W0} mol/L"),
            ("Initial Temp", f"{cfg.initial_conditions.T0} K"),
            ("Reactor Volume", f"{cfg.reactor.volume} L"),
            ("Catalyst Loading", f"{cfg.reactor.catalyst_loading} kg/L"),
            ("Catalyst activity", str(cfg.reactor.catalyst_activity)),
            ("Density", f"{cfg.reactor.rho} g/L"),
            ("Heat capacity", f"{cfg.reactor.Cp} J/(g·K)"),
            ("Jacket Temp", f"{cfg.jacket.T_jacket} K"),
            ("UA", f"{cfg.jacket.UA} J/(min·K)"),
            ("Activation Energy (fwd)", f"{cfg.kinetics.Ea_f} J/mol"),
            ("Pre-exponential (fwd)", f"{cfg.kinetics.A_f:.2e} L/(mol·min)"),
            ("Activation Energy (rev)", f"{cfg.kinetics.Ea_r} J/mol"),
            ("Pre-exponential (rev)", f"{cfg.kinetics.A_r:.2e} L/(mol·min)"),
            ("ΔH_rxn", f"{cfg.kinetics.delta_H_rxn} J/mol"),
            ("Simulation Time", f"{cfg.simulation.t_end} min"),
        ]
        header = "### Operating Conditions\n\n| Parameter | Value |\n|---|---|"
        return header + "\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)

    def _md_kpis(self) -> str:
        r = self._result
        t90_str = f"{r.time_to_90pct:.1f} min" if r.time_to_90pct else "Not reached"
        rows = [
            ("Final Conversion X_A", f"{r.final_conversion * 100:.2f}%"),
            ("Maximum Temperature", f"{r.max_temperature:.2f} K"),
            ("Time to 90% Conversion", t90_str),
            ("ODE Function Evaluations", str(r.n_func_evaluations)),
            ("Solver Status", r.solver_message),
        ]
        header = "### Summary KPIs\n\n| KPI | Value |\n|---|---|"
        return header + "\n" + "\n".join(f"| {k} | {v} |" for k, v in rows)

    def _md_safety(self) -> str:
        lines = ["### Safety Assessment\n"]
        status_icon = {"SAFE": "✅", "WARNING": "⚠️", "CRITICAL": "🚨"}[self._safety.overall_status]
        lines.append(f"**Overall Status:** {status_icon} {self._safety.overall_status}\n")
        for w in self._safety.warnings:
            lines.append(
                f"\n#### {w.emoji} [{w.severity.value}] {w.code} — {w.parameter}\n\n"
                f"- **Observed:** {w.observed}  |  **Limit:** {w.limit}\n"
                f"- **Cause:** {w.cause}\n"
                f"- **Consequence:** {w.consequence}\n"
                f"- **Action:** {w.action}\n"
            )
        return "\n".join(lines)

    def _figures_to_html(self) -> str:
        if not self._figures or not self._cfg.report.include_plots:
            return ""
        parts = ["<h2>Simulation Plots</h2>"]
        for index, (title, fig) in enumerate(self._figures.items()):
            html = pio.to_html(fig, full_html=False, include_plotlyjs=(index == 0))
            parts.append(f"<h3>{escape(title)}</h3>\n{html}")
        return "\n".join(parts)


# ─── HTML wrapper ──────────────────────────────────────────────────────────────


def _wrap_html(md_content: str, figures_html: str, timestamp: str) -> str:
    """Wrap Markdown-style report content in a styled HTML page."""
    # Simple Markdown → HTML: convert headers, bold, code
    import re
    html_body = escape(md_content)
    html_body = re.sub(r"^#### (.+)$", r"<h4>\1</h4>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^### (.+)$", r"<h3>\1</h3>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^## (.+)$", r"<h2>\1</h2>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"^# (.+)$", r"<h1>\1</h1>", html_body, flags=re.MULTILINE)
    html_body = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html_body)
    html_body = re.sub(r"`(.+?)`", r"<code>\1</code>", html_body)
    html_body = html_body.replace("\n\n---\n\n", "<hr>")

    # Convert markdown tables to HTML
    def md_table_to_html(match):
        lines = match.group(0).strip().split("\n")
        headers = [h.strip() for h in lines[0].strip("|").split("|")]
        rows = []
        for line in lines[2:]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows.append(cells)
        th = "".join(f"<th>{h}</th>" for h in headers)
        trs = "".join(
            "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>"
            for r in rows
        )
        return f"<table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>"

    html_body = re.sub(
        r"(\|.+\|\n\|[-| :]+\|\n(?:\|.+\|\n?)+)",
        md_table_to_html,
        html_body,
    )
    html_body = re.sub(r"\\([\\[\]*_`])", r"\1", html_body)
    html_body = html_body.replace("\n", "<br>")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>ReacTwin Simulation Report — {timestamp}</title>
  <style>
    body {{
      font-family: 'Inter', 'Segoe UI', sans-serif;
      background: #0d1117; color: #e6edf3;
      max-width: 1100px; margin: 0 auto; padding: 2rem 2.5rem;
      line-height: 1.7;
    }}
    h1 {{ color: #58a6ff; border-bottom: 2px solid #30363d; padding-bottom: .5rem; }}
    h2 {{ color: #79c0ff; margin-top: 2rem; }}
    h3 {{ color: #d2a8ff; margin-top: 1.5rem; }}
    table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
    th {{ background: #161b22; color: #79c0ff; padding: .6rem 1rem; text-align: left; }}
    td {{ padding: .5rem 1rem; border-bottom: 1px solid #21262d; }}
    tr:hover td {{ background: #161b22; }}
    code {{ background: #161b22; padding: .15rem .4rem; border-radius: 4px; color: #ffa657; }}
    hr {{ border: none; border-top: 1px solid #30363d; margin: 2rem 0; }}
    strong {{ color: #e6edf3; }}
    .footer {{ color: #8b949e; font-size: .85rem; margin-top: 3rem; text-align: center; }}
  </style>
</head>
<body>
  {html_body}
  {figures_html}
  <div class="footer">Generated by ReacTwin v1.0.0 &mdash; {timestamp}</div>
</body>
</html>"""
