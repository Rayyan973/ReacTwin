"""
reactwin/app/tab_report.py
────────────────────────────
Export Report tab — generate and download HTML report.
"""

from __future__ import annotations

import streamlit as st

from reactwin.app.ui_helpers import run_simulation_cached, section_header
from reactwin.configs.config_loader import load_config, SafetyConfig
from reactwin.safety.safety_monitor import SafetyMonitor
from reactwin.reports.report_generator import ReportGenerator
from reactwin.visualization.plots import (
    plot_conversion_vs_time,
    plot_temperature_vs_time,
    plot_concentrations_vs_time,
    plot_reaction_rate_vs_time,
    plot_heat_terms_vs_time,
)


def render_report_tab(params: dict) -> None:
    """Render the Export Report tab."""

    section_header("📄", "Simulation Report Generator")

    st.markdown("""
    Generate a self-contained HTML report containing operating conditions,
    engineering assumptions, KPIs, safety assessment, and all simulation plots.
    """)

    col1, col2 = st.columns([2, 1])
    with col1:
        author = st.text_input("Report Author", value="ReacTwin User")
        include_plots = st.checkbox("Include interactive plots", value=True)

    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        generate_btn = st.button("🔄 Generate Report", type="primary", width="stretch")

    report_inputs = (params, author, include_plots)
    if st.session_state.get("report_inputs") != report_inputs:
        st.session_state.pop("generated_report", None)

    if generate_btn:
        # Retrieve or run simulation
        if "result" in st.session_state:
            result = st.session_state["result"]
        else:
            with st.spinner("Running simulation…"):
                result = run_simulation_cached(params)
            st.session_state["result"] = result

        # Build safety report
        if "safety_report" in st.session_state:
            safety_report = st.session_state["safety_report"]
        else:
            safety_cfg = SafetyConfig(
                T_max=params["_safety_T_max"],
                X_min=params["_safety_X_min"],
                t_max_practical=params["_safety_t_max_practical"],
                UA_min_sufficient=params["_safety_UA_min_sufficient"],
            )
            monitor = SafetyMonitor(safety_cfg)
            safety_report = monitor.evaluate(
                result, UA=params["UA"],
                T_jacket=params["T_jacket"],
                t_end=params["t_end"],
            )

        # Build config
        cfg = load_config()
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
        cfg.report.author = author
        cfg.report.include_plots = include_plots

        # Collect figures
        figures = {}
        if include_plots:
            figures = {
                "Conversion vs Time": plot_conversion_vs_time(result),
                "Temperature vs Time": plot_temperature_vs_time(
                    result,
                    T_max_safe=params["_safety_T_max"],
                    T_jacket=params["T_jacket"],
                ),
                "Species Concentrations": plot_concentrations_vs_time(result),
                "Net Reaction Rate": plot_reaction_rate_vs_time(result),
                "Heat Generated vs Removed": plot_heat_terms_vs_time(result),
            }

        with st.spinner("Generating report…"):
            generator = ReportGenerator(cfg, result, safety_report, figures)
            html_content = generator.generate_html()

        st.session_state["generated_report"] = (html_content, generator.generate_markdown())
        st.session_state["report_inputs"] = report_inputs

    if "generated_report" in st.session_state:
        html_content, markdown = st.session_state["generated_report"]
        st.success("✅ Report generated successfully!")

        # Download button
        st.download_button(
            label="⬇️ Download HTML Report",
            data=html_content.encode("utf-8"),
            file_name="reactwin_simulation_report.html",
            mime="text/html",
            width="stretch",
        )

        # Preview markdown
        section_header("👁️", "Report Preview")
        with st.expander("View Markdown Report", expanded=False):
            st.markdown(markdown)
