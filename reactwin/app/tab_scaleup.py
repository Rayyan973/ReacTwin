"""
reactwin/app/tab_scaleup.py
─────────────────────────────
Scale-Up Analysis tab.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from reactwin.app.ui_helpers import section_header
from reactwin.configs.config_loader import ReactorSimConfig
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
    with st.spinner("⚙️ Running scale-up simulations…"):
        try:
            scenarios = _scaleup_scenarios(params)
        except Exception as exc:
            st.error(f"Scale-up simulation failed: {exc}")
            return

    # ── Summary table ──────────────────────────────────────────────────────────
    section_header("📊", "Scale-Up KPI Comparison")

    table_data = scaleup_summary_table(scenarios)
    df = pd.DataFrame(table_data)
    #some runs never reach 90%, so the whole column needs a display type
    df["Time to 90% [min]"] = df["Time to 90% [min]"].astype(str)
    st.dataframe(
        df,
        width="stretch",
    )

    # ── Scale-up chart ─────────────────────────────────────────────────────────
    section_header("📈", "Comparative Profiles")

    results_dict = {s.label: s.result for s in scenarios}
    fig = plot_scaleup_comparison(results_dict)
    st.plotly_chart(fig, width="stretch", key="chart_scaleup")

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


@st.cache_data(max_entries=16, show_spinner=False)
def _scaleup_scenarios(params: dict):
    cfg = ReactorSimConfig.model_validate(params["_config"])
    return run_scaleup_analysis(cfg)
