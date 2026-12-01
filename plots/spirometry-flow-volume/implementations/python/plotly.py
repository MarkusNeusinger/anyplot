""" anyplot.ai
spirometry-flow-volume: Spirometry Flow-Volume Loop
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
DEFICIT_FILL = "rgba(174, 48, 48, 0.12)" if THEME == "light" else "rgba(174, 48, 48, 0.40)"
BRAND = "#009E73"  # measured loop (always first series)
BLUE = "#4467A3"  # PEF landmark
MUTED = INK_MUTED  # predicted normal reference
# Flow deficit fill uses Imprint matte red #AE3030 (semantic: loss / obstruction) at low alpha

# Constants
FLOW_AXIS = "Flow (L/s)"  # a loop has an expiratory (positive) and an inspiratory (negative) limb on one axis

# Columns: set these to your table's column names
VOLUME = "Volume (L)"  # role: volume
FLOW_EXP = "Expiratory flow (L/s)"  # role: flow_expiratory
FLOW_INSP = "Inspiratory flow (L/s)"  # role: flow_inspiratory
VOLUME_PRED = "Predicted volume (L)"  # role: volume_predicted
FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"  # role: flow_predicted_expiratory
FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"  # role: flow_predicted_inspiratory
FEV1 = "FEV1 (L)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("spirometry.csv")
# Spirometry flow-volume loop for a patient with mild obstruction
n_points = 150
fvc, pef, fev1, pif = 4.2, 8.5, 3.1, -5.5  # measured FVC (L), PEF (L/s), FEV1 (L), peak inspiratory flow (L/s)
fvc_pred, pef_pred, pif_pred = 4.8, 10.2, -6.5  # predicted normal values

# Expiratory limb: sharp rise to PEF then roughly linear decline, peak pinned to the PEF value
t = np.linspace(0, 1, n_points)
flow_exp = (1 - t) ** 0.35 * (1 - np.exp(-30 * t))
flow_pred_exp = (1 - t) ** 0.3 * (1 - np.exp(-35 * t))

# Inspiratory limb: symmetric U-shape below the zero line (sin(pi t) is symmetric in t)
df = pd.DataFrame(
    {
        VOLUME: t * fvc,
        FLOW_EXP: np.maximum(flow_exp, 0) / flow_exp.max() * pef,
        FLOW_INSP: pif * np.sin(np.pi * t),
        VOLUME_PRED: t * fvc_pred,
        FLOW_PRED_EXP: np.maximum(flow_pred_exp, 0) / flow_pred_exp.max() * pef_pred,
        FLOW_PRED_INSP: pif_pred * np.sin(np.pi * t),
        FEV1: fev1,
    }
)

# Plot: reads only df and the constants above
fvc = df[VOLUME].max()
fvc_pred = df[VOLUME_PRED].max()
pef = df[FLOW_EXP].max()
fev1 = df[FEV1].iloc[0]
pef_volume = df[VOLUME][df[FLOW_EXP].idxmax()]

# Closed loops: expiratory limb out, inspiratory limb back
volume_measured = np.concatenate([df[VOLUME], df[VOLUME][::-1]])
flow_measured = np.concatenate([df[FLOW_EXP], df[FLOW_INSP][::-1]])
volume_predicted = np.concatenate([df[VOLUME_PRED], df[VOLUME_PRED][::-1]])
flow_predicted = np.concatenate([df[FLOW_PRED_EXP], df[FLOW_PRED_INSP][::-1]])

fig = go.Figure()

# Shaded deficit between predicted and measured expiratory curves (obstruction)
vol_common = np.linspace(0, min(fvc, fvc_pred), 120)
flow_pred_interp = np.interp(vol_common, df[VOLUME_PRED], df[FLOW_PRED_EXP])
flow_meas_interp = np.interp(vol_common, df[VOLUME], df[FLOW_EXP])

fig.add_trace(
    go.Scatter(
        x=np.concatenate([vol_common, vol_common[::-1]]),
        y=np.concatenate([flow_pred_interp, flow_meas_interp[::-1]]),
        fill="toself",
        fillcolor=DEFICIT_FILL,
        line={"width": 0},
        name="Flow Deficit",
        showlegend=True,
        hoverinfo="skip",
        legendrank=3,
    )
)

# Predicted normal loop (dashed reference, behind measured)
fig.add_trace(
    go.Scatter(
        x=volume_predicted,
        y=flow_predicted,
        mode="lines",
        line={"color": MUTED, "width": 2.5, "dash": "dash"},
        name="Predicted Normal",
        hovertemplate="<b>Predicted</b><br>Volume: %{x:.2f} L<br>Flow: %{y:.2f} L/s<extra></extra>",
        legendrank=2,
    )
)

# Measured loop (solid brand green)
fig.add_trace(
    go.Scatter(
        x=volume_measured,
        y=flow_measured,
        mode="lines",
        line={"color": BRAND, "width": 4, "shape": "spline"},
        name="Measured",
        hovertemplate="<b>Measured</b><br>Volume: %{x:.2f} L<br>Flow: %{y:.2f} L/s<extra></extra>",
        legendrank=1,
    )
)

# PEF marker sitting exactly on the curve peak
fig.add_trace(
    go.Scatter(
        x=[pef_volume],
        y=[pef],
        mode="markers",
        marker={"size": 16, "color": BLUE, "symbol": "diamond", "line": {"width": 2.5, "color": PAGE_BG}},
        name="PEF",
        showlegend=False,
        hovertemplate="<b>Peak Expiratory Flow</b><br>%{y:.1f} L/s at %{x:.2f} L<extra></extra>",
    )
)

# PEF annotation with arrow
fig.add_annotation(
    x=pef_volume,
    y=pef,
    text=f"<b>PEF = {pef:.1f} L/s</b>",
    showarrow=True,
    arrowhead=0,
    arrowwidth=2,
    arrowcolor=BLUE,
    ax=180,
    ay=-40,
    font={"size": 13, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=BLUE,
    borderwidth=1.5,
    borderpad=5,
)

# FEV1 vertical reference line
fig.add_shape(
    type="line",
    x0=fev1,
    x1=fev1,
    y0=-0.12 * pef,
    y1=np.interp(fev1, df[VOLUME], df[FLOW_EXP]),
    line={"color": INK_SOFT, "width": 1.5, "dash": "dashdot"},
)

fig.add_annotation(
    x=fev1,
    y=-0.15 * pef,
    text=f"FEV₁ = {fev1:.1f} L",
    showarrow=False,
    font={"size": 12, "color": INK_SOFT},
    bgcolor=ELEVATED_BG,
    borderpad=4,
)

# Clinical values annotation box
clinical_text = (
    f"<b>Spirometry Results</b><br>"
    f"FEV₁: <b>{fev1:.1f} L</b><br>"
    f"FVC: <b>{fvc:.1f} L</b><br>"
    f"FEV₁/FVC: <b>{fev1 / fvc:.0%}</b><br>"
    f"PEF: <b>{pef:.1f} L/s</b>"
)
fig.add_annotation(
    x=0.98,
    y=0.95,
    xref="paper",
    yref="paper",
    text=clinical_text,
    showarrow=False,
    font={"size": 13, "color": INK},
    align="left",
    bordercolor=INK_SOFT,
    borderwidth=1.5,
    borderpad=12,
    bgcolor=ELEVATED_BG,
    xanchor="right",
    yanchor="top",
)

# Zero flow reference line
fig.add_hline(y=0, line={"color": GRID, "width": 1.5})

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "spirometry-flow-volume · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": VOLUME, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "range": [-0.0625 * fvc_pred, fvc_pred + 1.8],
        "linecolor": INK_SOFT,
        "linewidth": 1.5,
        "ticks": "outside",
        "ticklen": 6,
        "tickcolor": INK_SOFT,
        "dtick": 1,
    },
    yaxis={
        "title": {"text": FLOW_AXIS, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "linewidth": 1.5,
        "ticks": "outside",
        "ticklen": 6,
        "tickcolor": INK_SOFT,
        "dtick": 2,
        "range": [df[FLOW_PRED_INSP].min() * 1.2, df[FLOW_PRED_EXP].max() * 1.25],
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.99,
        "y": 0.02,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "itemsizing": "constant",
        "tracegroupgap": 4,
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": BRAND, "font": {"size": 12, "color": INK}},
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
