"""
Interactive Plotly figure factory for the ReacTwin dashboard.

All functions return ``plotly.graph_objects.Figure`` objects with a
consistent dark engineering theme.  Figures are never displayed here —
callers (Streamlit app) handle rendering.
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from reactwin.simulation.solver import SimulationResult

_BG_COLOR = "#0d1117"
_PAPER_COLOR = "#161b22"
_GRID_COLOR = "#30363d"
_FONT_COLOR = "#e6edf3"
_ACCENT_COLORS = {
    "A": "#58a6ff",  # blue  — reactant A
    "B": "#3fb950",  # green — reactant B
    "E": "#f78166",  # coral — ester
    "W": "#d2a8ff",  # purple — water
    "T": "#ff7b72",  # red   — temperature
    "X": "#ffa657",  # amber — conversion
    "r": "#79c0ff",  # light blue — reaction rate
    "gen": "#f0883e",  # orange — heat generated
    "rem": "#58a6ff",  # blue   — heat removed
}

_LAYOUT_BASE = dict(
    paper_bgcolor=_PAPER_COLOR,
    plot_bgcolor=_BG_COLOR,
    font=dict(family="Inter, JetBrains Mono, monospace", color=_FONT_COLOR, size=12),
    xaxis=dict(gridcolor=_GRID_COLOR, zerolinecolor=_GRID_COLOR, linecolor=_GRID_COLOR),
    yaxis=dict(gridcolor=_GRID_COLOR, zerolinecolor=_GRID_COLOR, linecolor=_GRID_COLOR),
    legend=dict(
        bgcolor="rgba(22,27,34,0.9)",
        bordercolor=_GRID_COLOR,
        borderwidth=1,
    ),
    margin=dict(l=60, r=30, t=50, b=50),
    hovermode="x unified",
)


def _apply_theme(fig: go.Figure, title: str = "") -> go.Figure:
    """Apply the ReacTwin dark engineering theme to a figure."""
    layout = dict(_LAYOUT_BASE)
    if title:
        layout["title"] = {"text": title, "font": {"size": 15, "color": _FONT_COLOR}}
    fig.update_layout(**layout)
    return fig


def plot_conversion_vs_time(result: SimulationResult) -> go.Figure:
    """Fractional conversion X_A vs time."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.time,
            y=result.conversion * 100,
            mode="lines",
            name="Conversion X_A",
            line=dict(color=_ACCENT_COLORS["X"], width=2.5),
            fill="tozeroy",
            fillcolor="rgba(255,166,87,0.08)",
            hovertemplate="t = %{x:.1f} min<br>X = %{y:.2f}%<extra></extra>",
        )
    )
    # 90 % reference line
    fig.add_hline(
        y=90,
        line_dash="dash",
        line_color=_GRID_COLOR,
        annotation_text="90 % target",
        annotation_font_color=_FONT_COLOR,
    )
    fig.update_layout(
        xaxis_title="Time [min]",
        yaxis_title="Conversion [%]",
        yaxis=dict(range=[0, 105], gridcolor=_GRID_COLOR, zerolinecolor=_GRID_COLOR),
    )
    return _apply_theme(fig, "Conversion vs Time")


def plot_temperature_vs_time(
    result: SimulationResult,
    T_max_safe: float | None = None,
    T_jacket: float | None = None,
) -> go.Figure:
    """Reactor temperature profile with safety limit and jacket reference."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.time,
            y=result.T,
            mode="lines",
            name="Reactor T",
            line=dict(color=_ACCENT_COLORS["T"], width=2.5),
            hovertemplate="t = %{x:.1f} min<br>T = %{y:.2f} K<extra></extra>",
        )
    )
    if T_jacket is not None:
        fig.add_hline(
            y=T_jacket,
            line_dash="dot",
            line_color="#3fb950",
            annotation_text=f"T_jacket = {T_jacket:.0f} K",
            annotation_font_color="#3fb950",
        )
    if T_max_safe is not None:
        fig.add_hline(
            y=T_max_safe,
            line_dash="dash",
            line_color="#f85149",
            annotation_text=f"T_max = {T_max_safe:.0f} K",
            annotation_font_color="#f85149",
        )
    fig.update_layout(
        xaxis_title="Time [min]",
        yaxis_title="Temperature [K]",
    )
    return _apply_theme(fig, "Reactor Temperature vs Time")


def plot_concentrations_vs_time(result: SimulationResult) -> go.Figure:
    """All four species concentration profiles."""
    fig = go.Figure()
    species = [
        (result.C_A, "A (Acid)", _ACCENT_COLORS["A"]),
        (result.C_B, "B (Alcohol)", _ACCENT_COLORS["B"]),
        (result.C_E, "Ester", _ACCENT_COLORS["E"]),
        (result.C_W, "Water", _ACCENT_COLORS["W"]),
    ]
    for data, name, color in species:
        fig.add_trace(
            go.Scatter(
                x=result.time,
                y=data,
                mode="lines",
                name=name,
                line=dict(color=color, width=2),
                hovertemplate=f"{name}: %{{y:.4f}} mol/L<extra></extra>",
            )
        )
    fig.update_layout(
        xaxis_title="Time [min]",
        yaxis_title="Concentration [mol/L]",
    )
    return _apply_theme(fig, "Species Concentrations vs Time")


def plot_reaction_rate_vs_time(result: SimulationResult) -> go.Figure:
    """Net volumetric reaction rate over time."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.time,
            y=result.r_net,
            mode="lines",
            name="Net Rate r_net",
            line=dict(color=_ACCENT_COLORS["r"], width=2.5),
            fill="tozeroy",
            fillcolor="rgba(121,192,255,0.08)",
            hovertemplate="t = %{x:.1f} min<br>r = %{y:.6f} mol/(L·min)<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_color=_GRID_COLOR, line_width=1)
    fig.update_layout(
        xaxis_title="Time [min]",
        yaxis_title="Reaction Rate [mol/(L·min)]",
    )
    return _apply_theme(fig, "Net Reaction Rate vs Time")


def plot_heat_terms_vs_time(result: SimulationResult) -> go.Figure:
    """Heat generated vs heat removed by the cooling jacket."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.time,
            y=result.Q_gen,
            mode="lines",
            name="Q_gen (heat generated)",
            line=dict(color=_ACCENT_COLORS["gen"], width=2.5),
            hovertemplate="Q_gen = %{y:.1f} J/min<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=result.time,
            y=result.Q_rem,
            mode="lines",
            name="Q_rem (heat removed)",
            line=dict(color=_ACCENT_COLORS["rem"], width=2.5, dash="dash"),
            hovertemplate="Q_rem = %{y:.1f} J/min<extra></extra>",
        )
    )
    # trace generation forwards and removal backwards to close the shaded area
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([result.time, result.time[::-1]]),
            y=np.concatenate([result.Q_gen, result.Q_rem[::-1]]),
            fill="toself",
            fillcolor="rgba(240,136,62,0.1)",
            line=dict(color="rgba(0,0,0,0)"),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.update_layout(
        xaxis_title="Time [min]",
        yaxis_title="Heat Duty [J/min]",
    )
    return _apply_theme(fig, "Heat Generated vs Heat Removed")


def plot_scaleup_comparison(scaleup_results: dict[str, SimulationResult]) -> go.Figure:
    """Compare conversion and temperature profiles and their summary values."""
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=[
            "Conversion vs Time",
            "Temperature vs Time",
            "Max Temperature",
            "Final Conversion",
        ],
        vertical_spacing=0.14,
        horizontal_spacing=0.1,
    )

    colors = ["#58a6ff", "#3fb950", "#f78166", "#d2a8ff"]
    labels = list(scaleup_results)
    bar_colors = [colors[i % len(colors)] for i in range(len(labels))]

    for i, (label, res) in enumerate(scaleup_results.items()):
        color = colors[i % len(colors)]

        fig.add_trace(
            go.Scatter(
                x=res.time,
                y=res.conversion * 100,
                name=label,
                line=dict(color=color, width=2),
                legendgroup=label,
                showlegend=True,
                hovertemplate=f"{label}: %{{y:.1f}}%<extra></extra>",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=res.time,
                y=res.T,
                name=label,
                line=dict(color=color, width=2),
                legendgroup=label,
                showlegend=False,
                hovertemplate=f"{label}: %{{y:.2f}} K<extra></extra>",
            ),
            row=1,
            col=2,
        )

    fig.add_trace(
        go.Bar(
            x=labels,
            y=[r.max_temperature for r in scaleup_results.values()],
            marker_color=bar_colors,
            showlegend=False,
            hovertemplate="%{x}: %{y:.2f} K<extra></extra>",
        ),
        row=2,
        col=1,
    )

    fig.add_trace(
        go.Bar(
            x=labels,
            y=[r.final_conversion * 100 for r in scaleup_results.values()],
            marker_color=bar_colors,
            showlegend=False,
            hovertemplate="%{x}: %{y:.1f}%<extra></extra>",
        ),
        row=2,
        col=2,
    )

    fig.update_xaxes(title_text="Time [min]", row=1, col=1)
    fig.update_xaxes(title_text="Time [min]", row=1, col=2)
    fig.update_xaxes(title_text="Volume", row=2, col=1)
    fig.update_xaxes(title_text="Volume", row=2, col=2)
    fig.update_yaxes(title_text="Conversion [%]", row=1, col=1)
    fig.update_yaxes(title_text="Temperature [K]", row=1, col=2)
    fig.update_yaxes(title_text="Max T [K]", row=2, col=1)
    fig.update_yaxes(title_text="Final Conversion [%]", row=2, col=2)

    fig.update_layout(
        height=600,
        paper_bgcolor=_PAPER_COLOR,
        plot_bgcolor=_BG_COLOR,
        font=dict(family="Inter, monospace", color=_FONT_COLOR, size=11),
        legend=dict(bgcolor="rgba(22,27,34,0.9)", bordercolor=_GRID_COLOR, borderwidth=1),
        margin=dict(l=60, r=30, t=60, b=50),
        hovermode="x unified",
    )
    # use the same grid on all four panels
    for axis in ["xaxis", "yaxis", "xaxis2", "yaxis2", "xaxis3", "yaxis3", "xaxis4", "yaxis4"]:
        fig.update_layout({axis: dict(gridcolor=_GRID_COLOR, zerolinecolor=_GRID_COLOR)})

    return fig
