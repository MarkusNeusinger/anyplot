""" anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase boundary"  # role: phase_boundary
TRIPLE_POINT = "Triple point"  # role: triple_point
CRITICAL_POINT = "Critical point"  # role: critical_point

# Constants
SUBLIMATION = "Sublimation curve"  # BOUNDARY labels of the three curves, in drawing order
VAPORIZATION = "Vaporization curve"
MELTING = "Melting curve"

# Data: replace this block with your own table, for example df = pd.read_csv("phase_boundaries.csv")
# Water, Clausius-Clapeyron curves. Triple point 273.16 K / 611.73 Pa, critical point 647.096 K / 22.064 MPa.
triple_T, triple_P = 273.16, 611.73
critical_T, critical_P = 647.096, 22.064e6
gas_constant = 8.314  # J/(mol·K)
T_sub = np.linspace(200, triple_T, 80)  # sublimation, down to 200 K
P_sub = triple_P * np.exp((51059 / gas_constant) * (1 / triple_T - 1 / T_sub))
T_vap = np.linspace(triple_T, critical_T, 100)  # vaporization, ends at the critical point
P_vap = triple_P * np.exp((40670 / gas_constant) * (1 / triple_T - 1 / T_vap))
P_vap[-1] = critical_P  # the curve ends exactly at the tabulated critical point
slope = -7.4e-8  # K/Pa, the negative slope that is anomalous for water
P_melt = np.logspace(np.log10(triple_P), np.log10((200 - triple_T) / slope), 80)  # melting, down to 200 K
T_melt = triple_T + slope * (P_melt - triple_P)
df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([T_sub, T_vap, T_melt]),
        PRESSURE: np.concatenate([P_sub, P_vap, P_melt]),
        BOUNDARY: [SUBLIMATION] * 80 + [VAPORIZATION] * 100 + [MELTING] * 80,
    }
)

# Plot: reads only df and the constants above
# Curves in order (sublimation, vaporization, melting); the vaporization curve runs from the triple to the critical point
curves = [(str(name), rows) for name, rows in df.groupby(BOUNDARY, sort=False)]
sub, vap, melt = curves[0][1], curves[min(1, len(curves) - 1)][1], curves[-1][1]
triple_T, triple_P = vap[[TEMPERATURE, PRESSURE]].iloc[0]
critical_T, critical_P = vap[[TEMPERATURE, PRESSURE]].iloc[-1]

# Axis bounds from the data: 10 % below the coldest point, a decade above the highest pressure
x_min, x_max = df[TEMPERATURE].min() * 0.9, critical_T * 1.235
y_log_min = int(np.ceil(np.log10(df[PRESSURE].min())))
y_log_max = int(np.ceil(np.log10(df[PRESSURE].max()))) + 1
y_lo, y_hi = 10.0**y_log_min, 10.0**y_log_max

# Title font size: scale down for the long title
title_str = "Water P-T Phase Diagram · phase-diagram-pt · python · plotly · anyplot.ai"
title_fs = max(11, round(16 * (67 / len(title_str) if len(title_str) > 67 else 1.0)))

fig = go.Figure()


def fill_region(xs, ys, color):
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            fill="toself",
            mode="lines",
            line={"width": 0},
            fillcolor=color,
            showlegend=False,
            hoverinfo="skip",
        )
    )


# Phase region fills at low opacity
# GAS: below the sublimation and vaporization curves (Imprint ochre)
fill_region(
    np.concatenate([[x_min], sub[TEMPERATURE], vap[TEMPERATURE], [x_max, x_max, x_min]]),
    np.concatenate([[y_lo], sub[PRESSURE], vap[PRESSURE], [critical_P, y_lo, y_lo]]),
    "rgba(189,130,51,0.10)",
)
# SOLID: left of the melting curve, above the sublimation curve (Imprint blue)
fill_region(
    np.concatenate([sub[TEMPERATURE][::-1], [x_min, x_min, melt[TEMPERATURE].min()], melt[TEMPERATURE][::-1]]),
    np.concatenate([sub[PRESSURE][::-1], [sub[PRESSURE].iloc[0], y_hi, y_hi], melt[PRESSURE][::-1]]),
    "rgba(68,103,163,0.12)",
)
# LIQUID: between the melting and vaporization curves, up to the critical pressure (Imprint lavender)
below_critical = melt[PRESSURE] <= critical_P
fill_region(
    np.concatenate([vap[TEMPERATURE], [critical_T], melt[TEMPERATURE][below_critical][::-1]]),
    np.concatenate([vap[PRESSURE], [critical_P], melt[PRESSURE][below_critical][::-1]]),
    "rgba(196,117,253,0.10)",
)
# SUPERCRITICAL: above and right of the critical point (Imprint amber)
fill_region(
    [critical_T, x_max, x_max, critical_T, critical_T],
    [critical_P, critical_P, y_hi, y_hi, critical_P],
    "rgba(221,204,119,0.15)",
)

# Phase boundary curves
for i, (name, rows) in enumerate(curves):
    fig.add_trace(
        go.Scatter(
            x=rows[TEMPERATURE],
            y=rows[PRESSURE],
            mode="lines",
            line={"color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "width": 3.5},
            name=name,
            hovertemplate=f"<b>{name}</b><br>T: %{{x:.1f}} K<br>P: %{{y:.2e}} Pa<extra></extra>",
        )
    )

# Triple point (matte red diamond) and critical point (ochre star)
for name, color, symbol, (pt_T, pt_P) in [
    (TRIPLE_POINT, IMPRINT_PALETTE[4], "diamond", (triple_T, triple_P)),
    (CRITICAL_POINT, IMPRINT_PALETTE[3], "star", (critical_T, critical_P)),
]:
    fig.add_trace(
        go.Scatter(
            x=[pt_T],
            y=[pt_P],
            mode="markers",
            marker={"size": 16, "color": color, "symbol": symbol, "line": {"color": PAGE_BG, "width": 2}},
            name=name,
            hovertemplate=f"{name}<br>T: {pt_T:.2f} K<br>P: {pt_P:.4g} Pa<extra></extra>",
        )
    )

# Phase region labels, placed by fractions of the axes. Annotation y on a log axis is log10(Pa).
label_font = {"size": 16, "color": INK_MUTED, "family": "Arial Black"}
span_T = x_max - x_min
span_P = y_log_max - y_log_min
for text, x, y in [
    ("SOLID", x_min + 0.07 * span_T, y_log_min + 0.45 * span_P),
    ("LIQUID", critical_T * 0.66, y_log_min + 0.67 * span_P),
    ("GAS", x_min + 0.44 * span_T, y_log_min + 0.15 * span_P),
]:
    fig.add_annotation(x=x, y=y, text=text, font=label_font, showarrow=False, yref="y")
fig.add_annotation(
    x=(critical_T + x_max) / 2,
    y=y_log_max - 0.25,
    text="Supercritical<br>Fluid",
    font={"size": 14, "color": INK_MUTED, "family": "Arial Black"},
    showarrow=False,
    yref="y",
    xanchor="center",
)

# Special point annotations, offset so they stay clear of the converging curves
for name, pt_T, pt_P, color, (ax, ay) in [
    (TRIPLE_POINT, triple_T, triple_P, IMPRINT_PALETTE[4], (90, -60)),
    (CRITICAL_POINT, critical_T, critical_P, IMPRINT_PALETTE[3], (-120, -30)),
]:
    mantissa, exponent = f"{pt_P:.3e}".split("e")
    pressure_text = f"{pt_P:.2f} Pa" if pt_P < 1e4 else f"{float(mantissa):.3f}×10<sup>{int(exponent)}</sup> Pa"
    fig.add_annotation(
        x=pt_T,
        y=np.log10(pt_P),
        yref="y",
        text=f"{name}<br>({pt_T:.2f} K, {pressure_text})",
        font={"size": 12, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=color,
        borderwidth=1,
        ax=ax,
        ay=ay,
        arrowhead=2,
        arrowsize=1.2,
        arrowwidth=1.5,
        arrowcolor=color,
    )

# Dotted supercritical boundaries from the critical point
for xs, ys in [([critical_T, critical_T], [critical_P, y_hi]), ([critical_T, x_max], [critical_P, critical_P])]:
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": IMPRINT_PALETTE[3], "width": 2, "dash": "dot"},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Layout: theme-adaptive chrome, L-shaped frame (no mirrored top and right lines)
axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "showgrid": True,
    "gridwidth": 1,
    "gridcolor": GRID,
    "showline": True,
    "linecolor": INK_SOFT,
    "mirror": False,
    "zeroline": False,
}
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title_str, "font": {"size": title_fs, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={**axis_style, "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}}, "range": [x_min, x_max]},
    yaxis={
        **axis_style,
        "title": {"text": PRESSURE, "font": {"size": 12, "color": INK}},
        "type": "log",
        "range": [y_log_min, y_log_max],
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.98,
        "y": 0.04,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 100, "r": 80, "t": 80, "b": 80},
    showlegend=True,
    updatemenus=[
        {
            "type": "buttons",
            "direction": "left",
            "active": -1,
            "x": 0.98,
            "y": -0.15,
            "xanchor": "right",
            "buttons": [
                {"label": "Log Scale", "method": "relayout", "args": [{"yaxis.type": "log"}]},
                {"label": "Linear Scale", "method": "relayout", "args": [{"yaxis.type": "linear"}]},
            ],
            "font": {"size": 10, "color": INK},
            "bgcolor": ELEVATED_BG,
            "borderwidth": 1,
            "bordercolor": INK_SOFT,
        }
    ],
)

# Save: landscape 3200×1800 (width=800 height=450 scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
