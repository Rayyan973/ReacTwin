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
            "Initial [B] — Alcohol [mol/L]", min_value=0.1, max_value=10.0,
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
        t_end = st.slider(
            "Simulation Time [min]", min_value=10, max_value=600,
            value=int(cfg.simulation.t_end), step=10,
        )

        st.markdown("---")
        st.markdown(
            "<div style='text-align:center; color:#8b949e; font-size:0.75rem;'>"
            "ReacTwin v1.0.0 · MIT License"
            "</div>",
            unsafe_allow_html=True,
        )

    return {
        # Initial conditions
        "C_A0": C_A0,
        "C_B0": C_B0,
        "C_E0": 0.0,
        "C_W0": 0.0,
        "T0": T0,
        # Reactor
        "volume": volume,
        "catalyst_loading": catalyst_loading,
        "catalyst_activity": float(cfg.reactor.catalyst_activity),
        "rho": float(cfg.reactor.rho),
        "Cp": float(cfg.reactor.Cp),
        # Jacket
        "T_jacket": T_jacket,
        "UA": UA,
        # Kinetics
        "A_f": A_f,
        "Ea_f": Ea_f,
        "A_r": float(cfg.kinetics.A_r),
        "Ea_r": float(cfg.kinetics.Ea_r),
        "delta_H_rxn": delta_H_rxn,
        # Simulation
        "t_end": float(t_end),
        "n_points": int(cfg.simulation.n_points),
        "solver_method": cfg.simulation.solver_method,
        "rtol": float(cfg.simulation.rtol),
        "atol": float(cfg.simulation.atol),
        # Safety limits (pass through for checks)
        "_safety_T_max": float(cfg.safety.T_max),
        "_safety_X_min": float(cfg.safety.X_min),
        "_safety_t_max_practical": float(cfg.safety.t_max_practical),
        "_safety_UA_min_sufficient": float(cfg.safety.UA_min_sufficient),
    }
