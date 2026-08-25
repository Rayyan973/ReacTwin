"""
reactwin/app/tab_safety.py
────────────────────────────
Safety Report tab — HAZOP-style warnings.
"""

from __future__ import annotations

import streamlit as st

from reactwin.app.ui_helpers import run_simulation_cached, section_header
from reactwin.configs.config_loader import SafetyConfig
from reactwin.safety.safety_monitor import SafetyMonitor, Severity


def render_safety_tab(params: dict) -> None:
    """Render the Safety Report tab."""

    section_header("🛡️", "Safety Assessment")
    st.caption("Model checks only. These limits cannot establish plant safety.")

    # Retrieve cached result or run now
    if "result" in st.session_state:
        result = st.session_state["result"]
    else:
        with st.spinner("Running simulation for safety analysis…"):
            result = run_simulation_cached(params)
        st.session_state["result"] = result

    # Build safety config from params
    safety_cfg = SafetyConfig(
        T_max=params["_safety_T_max"],
        X_min=params["_safety_X_min"],
        t_max_practical=params["_safety_t_max_practical"],
        UA_min_sufficient=params["_safety_UA_min_sufficient"],
    )

    monitor = SafetyMonitor(safety_cfg)
    report = monitor.evaluate(
        result,
        UA=params["UA"],
        T_jacket=params["T_jacket"],
        t_end=params["t_end"],
    )

    # Store for report tab
    st.session_state["safety_report"] = report

    # ── Overall status banner ──────────────────────────────────────────────────
    status_colors = {"SAFE": "#3fb950", "WARNING": "#f0883e", "CRITICAL": "#f85149"}
    status_icons  = {"SAFE": "✅", "WARNING": "⚠️", "CRITICAL": "🚨"}
    status = report.overall_status
    color  = status_colors[status]
    icon   = status_icons[status]
    bg_rgb = {'SAFE': '63,185,80', 'WARNING': '240,136,62', 'CRITICAL': '248,81,73'}[status]

    st.markdown(f"""
    <div style="
        background: rgba({bg_rgb}, 0.1);
        border: 2px solid {color};
        border-radius: 10px;
        padding: 1.2rem 1.5rem;
        margin: 0.5rem 0 1.5rem 0;
        display: flex;
        align-items: center;
        gap: 1rem;
    ">
        <span style="font-size:2rem">{icon}</span>
        <div>
            <div style="font-size:1.2rem;font-weight:700;color:{color}">
                Overall Status: {status}
            </div>
            <div style="color:#8b949e;font-size:0.85rem;margin-top:0.2rem">
                {report.critical_count} critical · {report.warning_count} warnings · 
                {len(report.warnings) - report.critical_count - report.warning_count} info
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Safety limits reference ────────────────────────────────────────────────
    section_header("📏", "Safety Envelope (Current Settings)")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Max Temp Limit", f"{params['_safety_T_max']:.0f} K",
                delta=f"Δ = {result.max_temperature - params['_safety_T_max']:+.1f} K",
                delta_color="inverse")
    col2.metric("Min Conversion", f"{params['_safety_X_min']*100:.0f}%",
                delta=f"Observed: {result.final_conversion*100:.1f}%",
                delta_color="normal" if result.final_conversion >= params["_safety_X_min"] else "inverse")
    col3.metric("Max Batch Time", f"{params['_safety_t_max_practical']:.0f} min",
                delta=f"Used: {params['t_end']:.0f} min")
    col4.metric("Min UA", f"{params['_safety_UA_min_sufficient']:.0f} J/(min·K)",
                delta=f"Δ = {params['UA'] - params['_safety_UA_min_sufficient']:+.0f}",
                delta_color="normal")

    # ── Detailed warnings ──────────────────────────────────────────────────────
    section_header("⚠️", "Detailed Warnings")

    severity_order = {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2}
    sorted_warnings = sorted(report.warnings, key=lambda w: severity_order[w.severity])

    for w in sorted_warnings:
        css_class = f"warning-{w.severity.value}"
        observed_html = str(w.observed).replace("<", "&lt;").replace(">", "&gt;")
        limit_html = str(w.limit).replace("<", "&lt;").replace(">", "&gt;")

        st.markdown(f"""
        <div class="warning-card {css_class}">
            <div class="warning-title" style="color:{w.color}">
                {w.emoji} [{w.severity.value}] {w.code} &mdash; {w.parameter}
            </div>
            <div class="warning-row">
                <strong>Observed:</strong> {observed_html} &nbsp;|&nbsp;
                <strong>Limit:</strong> {limit_html}
            </div>
            <div class="warning-row"><strong>Cause:</strong> {w.cause}</div>
            <div class="warning-row"><strong>Consequence:</strong> {w.consequence}</div>
            <div class="warning-row"><strong>Recommended Action:</strong> {w.action}</div>
        </div>
        """, unsafe_allow_html=True)
