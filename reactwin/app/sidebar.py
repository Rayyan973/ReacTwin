"""
reactwin/app/sidebar.py
─────────────────────────
Streamlit sidebar — all parameter inputs.

Returns a flat dict consumed by every tab.
"""

from __future__ import annotations

import streamlit as st

from reactwin.configs.config_loader import load_config


def render_sidebar() -> dict:
    """
    Render the parameter input sidebar and return a flat params dict.

    Returns
    -------
    dict
        All simulation parameters as a flat mapping (ready for
        ``BatchReactor.run(overrides=...)``)
    """
    cfg = load_config()  # load defaults

    with st.sidebar:
        # ── Logo / title ──────────────────────────────────────────────────────
        st.markdown("""
        <div class="sidebar-logo">
            <h1>⚗️ ReacTwin</h1>
            <p>Batch Esterification Digital Twin</p>
        </div>
        """, unsafe_allow_html=True)

        # ── Initial Conditions ────────────────────────────────────────────────
        st.markdown("#### 🧪 Initial Conditions")
        C_A0 = st.number_input(
            "Initial [A] — Acid [mol/L]", min_value=0.1, max_value=10.0,
            value=float(cfg.initial_conditions.C_A0), step=0.1, format="%.2f",
        )
        C_B0 = st.number_input(
            "Initial [B] — Alcohol [mol/L]", min_value=0.0, max_value=10.0,
            value=float(cfg.initial_conditions.C_B0), step=0.1, format="%.2f",
        )
        T0 = st.number_input(
            "Initial Temperature [K]", min_value=270.0, max_value=500.0,
            value=float(cfg.initial_conditions.T0), step=1.0, format="%.1f",
        )

        st.markdown("---")

        # ── Reactor Configuration ─────────────────────────────────────────────
        st.markdown("#### ⚙️ Reactor Configuration")
        volume = st.number_input(
            "Reactor Volume [L]", min_value=1.0, max_value=10000.0,
            value=float(cfg.reactor.volume), step=1.0, format="%.1f",
        )
        catalyst_loading = st.number_input(
            "Catalyst Loading [kg/L]", min_value=0.0, max_value=1.0,
            value=float(cfg.reactor.catalyst_loading), step=0.01, format="%.3f",
        )

        st.markdown("---")

        # ── Cooling Jacket ────────────────────────────────────────────────────
        st.markdown("#### 🌡️ Cooling Jacket")
        T_jacket = st.number_input(
            "Jacket Temperature [K]", min_value=250.0, max_value=400.0,
            value=float(cfg.jacket.T_jacket), step=1.0, format="%.1f",
        )
        UA = st.number_input(
            "UA — Heat Transfer [J/(min·K)]", min_value=0.0, max_value=50000.0,
            value=float(cfg.jacket.UA), step=50.0, format="%.1f",
        )

        st.markdown("---")

        # ── Kinetics ──────────────────────────────────────────────────────────
        st.markdown("#### 🔥 Reaction Kinetics")
        Ea_f = st.number_input(
            "Activation Energy Ea_f [J/mol]", min_value=1000.0, max_value=200000.0,
            value=float(cfg.kinetics.Ea_f), step=1000.0, format="%.0f",
        )
        A_f = st.number_input(
            "Pre-exponential A_f [L/(mol·min)]", min_value=1.0, max_value=1e12,
            value=float(cfg.kinetics.A_f), step=1e6, format="%.2e",
        )
        delta_H_rxn = st.number_input(
            "ΔH_rxn [J/mol] (neg = exothermic)", min_value=-200000.0, max_value=0.0,
            value=float(cfg.kinetics.delta_H_rxn), step=1000.0, format="%.0f",
        )

        st.markdown("---")

        # ── Simulation Settings ───────────────────────────────────────────────
        st.markdown("#### ⏱️ Simulation Settings")
        t_end: float
        duration = cfg.simulation.t_end
        if 10 <= duration <= 600 and duration % 10 == 0:
            t_end = st.slider("Simulation Time [min]", 10, 600, int(duration), step=10)
        else:
            t_end = st.number_input("Simulation Time [min]", value=duration, min_value=0.0)

        st.markdown("---")
        st.markdown(
            "<div style='text-align:center; color:#8b949e; font-size:0.75rem;'>"
            "ReacTwin v1.0.0 · MIT License"
            "</div>",
            unsafe_allow_html=True,
        )

    cfg.initial_conditions.C_A0 = C_A0
    cfg.initial_conditions.C_B0 = C_B0
    cfg.initial_conditions.T0 = T0
    cfg.reactor.volume = volume
    cfg.reactor.catalyst_loading = catalyst_loading
    cfg.jacket.T_jacket = T_jacket
    cfg.jacket.UA = UA
    cfg.kinetics.A_f = A_f
    cfg.kinetics.Ea_f = Ea_f
    cfg.kinetics.delta_H_rxn = delta_H_rxn
    cfg.simulation.t_end = float(t_end)

    #keep the same input snapshot for the charts, scale-up and report
    params: dict = {"_config": cfg.model_dump()}
    for section in (cfg.initial_conditions, cfg.reactor, cfg.jacket, cfg.kinetics, cfg.simulation):
        params.update(section.model_dump())
    for key, value in cfg.safety.model_dump().items():
        params[f"_safety_{key}"] = value
    return params
