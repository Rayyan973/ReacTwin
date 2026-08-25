"""
reactwin/app/tab_simulation.py
────────────────────────────────
Simulation tab — KPI cards + all 5 Plotly charts.
"""

from __future__ import annotations

import streamlit as st

from reactwin.app.ui_helpers import render_kpi_cards, run_simulation_cached, section_header
from reactwin.visualization.plots import (
    plot_conversion_vs_time,
    plot_concentrations_vs_time,
    plot_heat_terms_vs_time,
    plot_reaction_rate_vs_time,
    plot_temperature_vs_time,
)


def render_simulation_tab(params: dict) -> None:
    """Render the main Simulation tab content."""

    st.markdown("""
    <div class="reaction-eq">
        A (Acid) + B (Alcohol) ⇌ Ester + Water &nbsp;&nbsp;|&nbsp;&nbsp;
        r = (1 + loading·activity)·k_f·[A]·[B] − k_r·[E]·[W] &nbsp;&nbsp;|&nbsp;&nbsp;
        k(T) = A·exp(−Ea/RT)
    </div>
    """, unsafe_allow_html=True)

    # ── Run simulation ─────────────────────────────────────────────────────────
    with st.spinner(f"⚙️ Solving ODE system ({params['solver_method']})…"):
        try:
            result = run_simulation_cached(params)
        except (RuntimeError, ValueError, ArithmeticError) as exc:
            for key in ("result", "params", "safety_report", "generated_report"):
                st.session_state.pop(key, None)
            st.error(f"❌ Solver failed: {exc}")
            st.stop()

    # Store result in session state for other tabs
    st.session_state["result"] = result
    st.session_state["params"] = params

    # ── KPI cards ──────────────────────────────────────────────────────────────
    section_header("📊", "Engineering KPIs")
    render_kpi_cards(result, params["T_jacket"], params["_safety_X_min"])

    # ── Simulation summary ─────────────────────────────────────────────────────
    section_header("📋", "Simulation Summary")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Solver Method", params["solver_method"])
        st.metric("ODE Evaluations", f"{result.n_func_evaluations:,}")
    with col2:
        st.metric("Simulation Time", f"{params['t_end']:.0f} min")
        st.metric("Output Points", f"{params['n_points']:,}")
    with col3:
        st.metric("Solver Status", "✓ Converged" if result.solver_success else "✗ Failed")
        st.metric("Reactor Volume", f"{params['volume']:.1f} L")

    # ── Engineering assumptions expander ──────────────────────────────────────
    with st.expander("📝 Engineering Assumptions", expanded=False):
        st.markdown("""
        1. **Ideal liquid-phase mixture** — activity coefficients = 1
        2. **Elementary rate law** — 2nd-order forward and reverse
        3. **Perfectly stirred BSTR** — no spatial gradients
        4. **Constant ρ and C_p** — independent of composition/temperature
        5. **Constant jacket temperature** — large coolant flow assumed
        6. **No heat losses to surroundings** — only jacket removal modelled
        7. **No phase change** — entirely liquid-phase reaction
        8. **Catalyst as linear rate enhancer** — activity factor scales r_f
        """)

    # ── Charts ─────────────────────────────────────────────────────────────────
    section_header("📈", "Simulation Charts")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        fig_X = plot_conversion_vs_time(result)
        st.plotly_chart(fig_X, width="stretch", key="chart_conversion")

    with chart_col2:
        fig_T = plot_temperature_vs_time(
            result,
            T_max_safe=params["_safety_T_max"],
            T_jacket=params["T_jacket"],
        )
        st.plotly_chart(fig_T, width="stretch", key="chart_temperature")

    fig_conc = plot_concentrations_vs_time(result)
    st.plotly_chart(fig_conc, width="stretch", key="chart_concentrations")

    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        fig_rate = plot_reaction_rate_vs_time(result)
        st.plotly_chart(fig_rate, width="stretch", key="chart_rate")

    with chart_col4:
        fig_heat = plot_heat_terms_vs_time(result)
        st.plotly_chart(fig_heat, width="stretch", key="chart_heat")
