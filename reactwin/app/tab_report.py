"""
reactwin/app/tab_report.py
────────────────────────────
Export Report tab — generate and download HTML report.
"""

from __future__ import annotations

import streamlit as st

from reactwin.app.ui_helpers import section_header
from reactwin.configs.config_loader import ReactorSimConfig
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

    cfg = ReactorSimConfig.model_validate(params["_config"])
    col1, col2 = st.columns([2, 1])
    with col1:
        author = st.text_input("Report Author", value=cfg.report.author)
        include_plots = st.checkbox("Include interactive plots", value=cfg.report.include_plots)

    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        generate_btn = st.button("🔄 Generate Report", type="primary", width="stretch")

    report_inputs = (params, author, include_plots)
    if st.session_state.get("report_inputs") != report_inputs:
        st.session_state.pop("generated_report", None)

    if generate_btn:
        result = st.session_state["result"]
        safety_report = st.session_state["safety_report"]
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

        st.session_state["generated_report"] = (html_content, generator.generate_markdown(), generator.filename)
        st.session_state["report_inputs"] = report_inputs

    if "generated_report" in st.session_state:
        html_content, markdown, filename = st.session_state["generated_report"]
        st.success("✅ Report generated successfully!")

        # Download button
        st.download_button(
            label="⬇️ Download HTML Report",
            data=html_content.encode("utf-8"),
            file_name=filename,
            mime="text/html",
            width="stretch",
        )

        # Preview markdown
        section_header("👁️", "Report Preview")
        with st.expander("View Markdown Report", expanded=False):
            st.markdown(markdown)
