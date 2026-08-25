"""
reactwin/app/main.py
──────────────────────
ReacTwin Streamlit Dashboard — Main Application Entry Point

Architecture:
    - Sidebar: parameter inputs (overriding default YAML config)
    - Tab 1: Live Simulation — KPI cards + 5 Plotly charts
    - Tab 2: Scale-Up Analysis
    - Tab 3: Safety Report
    - Tab 4: Export Report
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure package is importable when launched via `streamlit run`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import streamlit as st
from yaml import YAMLError

from reactwin.app.sidebar import render_sidebar
from reactwin.app.tab_simulation import render_simulation_tab
from reactwin.app.tab_scaleup import render_scaleup_tab
from reactwin.app.tab_safety import render_safety_tab
from reactwin.app.tab_report import render_report_tab


# ─── Page config (must be first Streamlit call) ────────────────────────────────

st.set_page_config(
    page_title="ReacTwin | Batch Esterification Digital Twin",
    page_icon="⚗️",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": (
            "**ReacTwin** — A Digital Twin for Batch Esterification Reactor Analysis.\n\n"
            "Built with Python · SciPy · Plotly · Streamlit"
        )
    },
)


# ─── Global CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* ── Import Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

/* ── Root overrides ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, sans-serif !important;
}

/* ── Background ── */
.stApp { background: #0d1117; }
section[data-testid="stSidebar"] { background: #161b22 !important; }

/* ── Sidebar header ── */
.sidebar-logo {
    text-align: center;
    padding: 1rem 0 1.5rem 0;
    border-bottom: 1px solid #30363d;
    margin-bottom: 1.2rem;
}
.sidebar-logo h1 {
    color: #58a6ff;
    font-size: 1.8rem;
    font-weight: 700;
    letter-spacing: -0.5px;
    margin: 0;
}
.sidebar-logo p {
    color: #8b949e;
    font-size: 0.75rem;
    margin: 0.2rem 0 0 0;
    font-family: 'JetBrains Mono', monospace;
}

/* ── KPI cards ── */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 1rem;
    margin: 1rem 0 1.5rem 0;
}
.kpi-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    transition: border-color 0.2s;
}
.kpi-card:hover { border-color: #58a6ff; }
.kpi-label {
    color: #8b949e;
    font-size: 0.72rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-bottom: 0.4rem;
    font-family: 'JetBrains Mono', monospace;
}
.kpi-value {
    color: #e6edf3;
    font-size: 1.65rem;
    font-weight: 700;
    line-height: 1;
}
.kpi-unit {
    color: #8b949e;
    font-size: 0.78rem;
    margin-top: 0.25rem;
}
.kpi-delta-up   { color: #3fb950; font-size: 0.8rem; }
.kpi-delta-down { color: #f85149; font-size: 0.8rem; }

/* ── Section headers ── */
.section-header {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin: 1.5rem 0 0.8rem 0;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #21262d;
}
.section-header h3 {
    color: #79c0ff;
    font-size: 1rem;
    font-weight: 600;
    margin: 0;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

/* ── Warning cards ── */
.warning-card {
    border-radius: 8px;
    padding: 1rem 1.2rem;
    margin: 0.7rem 0;
    border-left: 4px solid;
}
.warning-CRITICAL { background: rgba(248,81,73,0.08); border-color: #f85149; }
.warning-WARNING  { background: rgba(240,136,62,0.08); border-color: #f0883e; }
.warning-INFO     { background: rgba(88,166,255,0.08); border-color: #58a6ff; }
.warning-title { font-weight: 600; font-size: 0.9rem; margin-bottom: 0.4rem; }
.warning-row   { font-size: 0.83rem; color: #c9d1d9; margin: 0.2rem 0; }

/* ── Status badge ── */
.status-badge {
    display: inline-block;
    padding: 0.3rem 0.9rem;
    border-radius: 20px;
    font-size: 0.82rem;
    font-weight: 600;
    font-family: 'JetBrains Mono', monospace;
}
.status-SAFE     { background: rgba(63,185,80,0.2);  color: #3fb950; }
.status-WARNING  { background: rgba(240,136,62,0.2); color: #f0883e; }
.status-CRITICAL { background: rgba(248,81,73,0.2);  color: #f85149; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: #161b22;
    border-radius: 8px;
    border: 1px solid #30363d;
    padding: 0.2rem;
    gap: 0.2rem;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: #8b949e !important;
    border-radius: 6px;
    font-weight: 500;
}
.stTabs [aria-selected="true"] {
    background: #21262d !important;
    color: #58a6ff !important;
}

/* ── Inputs ── */
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stSelectbox"] {
    background: #0d1117 !important;
    border: 1px solid #30363d !important;
    color: #e6edf3 !important;
    border-radius: 6px !important;
}
[data-testid="stSlider"] .st-bo { background: #58a6ff; }

/* ── Plotly chart container ── */
[data-testid="stPlotlyChart"] {
    border: 1px solid #21262d;
    border-radius: 10px;
    overflow: hidden;
}

/* ── Main header ── */
.main-header {
    background: linear-gradient(135deg, #161b22 0%, #0d1117 100%);
    border: 1px solid #30363d;
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
}
.main-header h1 {
    color: #58a6ff;
    font-size: 1.9rem;
    font-weight: 700;
    margin: 0 0 0.3rem 0;
}
.main-header p {
    color: #8b949e;
    font-size: 0.85rem;
    margin: 0;
    font-family: 'JetBrains Mono', monospace;
}

/* ── Reaction equation ── */
.reaction-eq {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 0.7rem 1.2rem;
    font-family: 'JetBrains Mono', monospace;
    color: #d2a8ff;
    font-size: 0.95rem;
    text-align: center;
    margin: 0.5rem 0 1rem 0;
}

/* ── Assumption expander ── */
details summary { color: #8b949e; cursor: pointer; font-size: 0.85rem; }
</style>
""", unsafe_allow_html=True)


def main() -> None:
    """Entry point for `streamlit run reactwin/app/main.py`."""

    # ── Sidebar ────────────────────────────────────────────────────────────────
    try:
        params = render_sidebar()
    except (ValueError, YAMLError, OSError, st.errors.StreamlitAPIException) as exc:
        st.error(f"Check the reactor configuration and sidebar limits. {exc}")
        return

    # ── Main header ────────────────────────────────────────────────────────────
    st.markdown(f"""
    <div class="main-header">
        <h1>⚗️ ReacTwin</h1>
        <p>A Digital Twin for Batch Esterification Reactor Analysis &nbsp;·&nbsp;
           A + B ⇌ Ester + Water &nbsp;·&nbsp; {params['solver_method']} ODE Solver</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Navigation tabs ─────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔬 Simulation",
        "📐 Scale-Up Analysis",
        "🛡️ Safety Report",
        "📄 Export Report",
    ])

    with tab1:
        render_simulation_tab(params)

    with tab2:
        render_scaleup_tab(params)

    with tab3:
        render_safety_tab(params)

    with tab4:
        render_report_tab(params)


if __name__ == "__main__":
    main()
