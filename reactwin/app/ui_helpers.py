"""
reactwin/app/ui_helpers.py
────────────────────────────
Reusable Streamlit UI components.
"""

from __future__ import annotations

import streamlit as st

from reactwin.simulation.solver import SimulationResult


def kpi_card_html(label: str, value: str, unit: str = "", delta: str = "", delta_up: bool = True) -> str:
    """Return HTML for a single KPI card."""
    delta_class = "kpi-delta-up" if delta_up else "kpi-delta-down"
    delta_html = f'<div class="{delta_class}">{delta}</div>' if delta else ""
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        <div class="kpi-unit">{unit}</div>
        {delta_html}
    </div>
    """


def render_kpi_cards(result: SimulationResult, T_jacket: float) -> None:
    """Render the 5 main KPI cards for a simulation result."""
    t90_str = f"{result.time_to_90pct:.1f}" if result.time_to_90pct else "—"

    import numpy as np
    peak_q_gen = float(np.max(result.Q_gen))
    peak_q_rem = float(np.max(result.Q_rem))
    cooling_delta = peak_q_rem - peak_q_gen

    cards_html = '<div class="kpi-grid">'
    cards_html += kpi_card_html(
        "Final Conversion",
        f"{result.final_conversion * 100:.1f}",
        "%",
        delta="✓ Target: 70%" if result.final_conversion >= 0.70 else "✗ Below target",
        delta_up=result.final_conversion >= 0.70,
    )
    cards_html += kpi_card_html(
        "Max Temperature",
        f"{result.max_temperature:.1f}",
        "K",
    )
    cards_html += kpi_card_html(
        "ΔT above Jacket",
        f"{result.max_temperature - T_jacket:.1f}",
        "K",
    )
    cards_html += kpi_card_html(
        "Time to 90% Conv.",
        t90_str,
        "min",
    )
    cards_html += kpi_card_html(
        "Cooling Balance",
        f"{cooling_delta:+.0f}",
        "J/min surplus",
        delta="✓ Adequate" if cooling_delta >= 0 else "✗ Deficit",
        delta_up=cooling_delta >= 0,
    )
    cards_html += "</div>"
    st.html(cards_html)


def section_header(icon: str, title: str) -> None:
    """Render a styled section header."""
    st.markdown(
        f'<div class="section-header"><span>{icon}</span><h3>{title}</h3></div>',
        unsafe_allow_html=True,
    )


@st.cache_data(max_entries=16, show_spinner=False)
def run_simulation_cached(params: dict):
    """Run the simulation and cache the result by input parameters."""
    from reactwin.simulation.solver import run_simulation

    sim_params = {k: v for k, v in params.items() if not k.startswith("_")}
    return run_simulation(**sim_params)
