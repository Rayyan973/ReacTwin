"""
reactwin/app/tab_scaleup.py
─────────────────────────────
Scale-Up Analysis tab.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from reactwin.app.ui_helpers import section_header
from reactwin.configs.config_loader import load_config, ReactorSimConfig
from reactwin.scaleup.scaleup_engine import (
    run_scaleup_analysis,
    scaleup_summary_table,
    scaleup_explanation,
)
from reactwin.visualization.plots import plot_scaleup_comparison


def render_scaleup_tab(params: dict) -> None:
    """Render the Scale-Up Analysis tab."""

    section_header("📐", "Reactor Scale-Up Analysis")

    st.markdown(scaleup_explanation(), unsafe_allow_html=False)

    # ── Build override config for scaleup engine ───────────────────────────────
    cfg = _build_config_from_params(params)

    with st.spinner("⚙️ Running scale-up simulations…"):
        try:
            scenarios = run_scaleup_analysis(cfg)
        except Exception as exc:
            st.error(f"Scale-up simulation failed: {exc}")
            return

    # ── Summary table ──────────────────────────────────────────────────────────
    section_header("📊", "Scale-Up KPI Comparison")

    table_data = scaleup_summary_table(scenarios)
    df = pd.DataFrame(table_data)
    st.dataframe(
        df.style.format(precision=2).background_gradient(
            subset=["Max Temp [K]"], cmap="RdYlGn_r"
        ).background_gradient(
            subset=["Final Conversion [%]"], cmap="RdYlGn"
        ),
        use_container_width=True,
    )

    # ── Scale-up chart ─────────────────────────────────────────────────────────
    section_header("📈", "Comparative Profiles")

    results_dict = {s.label: s.result for s in scenarios}
    fig = plot_scaleup_comparison(results_dict)
    st.plotly_chart(fig, use_container_width=True, key="chart_scaleup")

    # ── Per-scenario insights ──────────────────────────────────────────────────
    section_header("🔍", "Per-Volume Insights")

    cols = st.columns(len(scenarios))
    colors = ["#58a6ff", "#3fb950", "#f78166"]
    for i, (col, s) in enumerate(zip(cols, scenarios)):
        color = colors[i % len(colors)]
        t90_text = f"{s.time_to_90pct:.1f} min" if s.time_to_90pct else "Not reached"
        with col:
            st.markdown(f"""
            <div class="kpi-card" style="border-color:{color}">
                <div class="kpi-label" style="color:{color}">{s.label}</div>
                <div style="font-size:0.82rem; color:#c9d1d9; margin-top:0.5rem">
                    <b>Max T:</b> {s.max_temperature:.2f} K<br>
                    <b>Conv.:</b> {s.final_conversion*100:.1f}%<br>
                    <b>t@90%:</b> {t90_text}<br>
                    <b>UA:</b> {s.ua_scaled:.0f} J/(min·K)<br>
                    <b>Peak Q_gen:</b> {s.peak_q_gen:.0f} J/min<br>
                    <b>Peak Q_rem:</b> {s.peak_q_rem:.0f} J/min
                </div>
            </div>
            """, unsafe_allow_html=True)


def _build_config_from_params(params: dict) -> ReactorSimConfig:
    """
    Build a ReactorSimConfig from the sidebar params dict.

    Uses the default config as base and applies sidebar overrides.
    """
    import copy, yaml
    from pathlib import Path

    cfg = load_config()
    # Apply user overrides
    cfg.kinetics.A_f = params["A_f"]
    cfg.kinetics.Ea_f = params["Ea_f"]
    cfg.kinetics.delta_H_rxn = params["delta_H_rxn"]
    cfg.initial_conditions.C_A0 = params["C_A0"]
    cfg.initial_conditions.C_B0 = params["C_B0"]
    cfg.initial_conditions.T0 = params["T0"]
    cfg.reactor.volume = params["volume"]
    cfg.reactor.catalyst_loading = params["catalyst_loading"]
    cfg.jacket.T_jacket = params["T_jacket"]
    cfg.jacket.UA = params["UA"]
    cfg.simulation.t_end = params["t_end"]
    return cfg
