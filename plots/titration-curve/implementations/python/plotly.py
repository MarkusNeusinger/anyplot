"""anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme — Imprint palette chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette — 8 hues, theme-independent
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NEUTRAL_PH = 7.0  # a strong acid/strong base titration ends at neutral pH
PH_AXIS = [0, 14]  # the full pH scale

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
c_acid, v_acid, c_base = 0.1, 25.0, 0.1
volume_ml = np.unique(
    np.concatenate([np.linspace(0.0, 24.0, 80), np.linspace(24.0, 26.0, 30), np.linspace(26.0, 50.0, 50)])
)
ph = np.zeros_like(volume_ml)
for i, v in enumerate(volume_ml):
    total_vol = (v_acid + v) / 1000.0
    diff = c_acid * v_acid / 1000.0 - c_base * v / 1000.0
    if diff > 1e-10:
        ph[i] = -np.log10(diff / total_vol)
    elif diff < -1e-10:
        ph[i] = 14.0 + np.log10(-diff / total_vol)
    else:
        ph[i] = NEUTRAL_PH
df = pd.DataFrame({VOLUME: volume_ml, PH: np.clip(ph, 0, 14)})

# Plot: reads only df and the constants above
volume_ml = df[VOLUME].to_numpy()
ph = df[PH].to_numpy()

# Derivative on a log scale, to reveal both the spike and the subtle pre/post-equivalence variation
dph_dv_log = np.clip(np.gradient(ph, volume_ml), 1e-4, None)

# Equivalence point: where the curve crosses neutral pH
eq_volume = float(np.interp(NEUTRAL_PH, ph, volume_ml))
eq_ph = NEUTRAL_PH

# Excess acid region: the gradual pH change zone before the steep transition.
# Not called a buffer region: strong acid-base titrations have no true buffer capacity
ea_start, ea_end = 0.2 * eq_volume, 0.8 * eq_volume
ea_mask = (volume_ml >= ea_start) & (volume_ml <= ea_end)

# Figure
fig = make_subplots(specs=[[{"secondary_y": True}]])

# Excess acid region shading
ea_v = volume_ml[ea_mask]
ea_p = ph[ea_mask]
fig.add_trace(
    go.Scatter(
        x=np.concatenate([ea_v, ea_v[::-1]]),
        y=np.concatenate([ea_p, np.zeros(len(ea_p))]),
        fill="toself",
        fillcolor="rgba(68,103,163,0.10)",
        line={"width": 0},
        name="Excess Acid Region",
        hoverinfo="skip",
    ),
    secondary_y=False,
)

# pH curve — Imprint pos 1 (brand green), always first series
fig.add_trace(
    go.Scatter(
        x=volume_ml,
        y=ph,
        mode="lines",
        name=PH,
        line={"color": IMPRINT[0], "width": 3.0},
        hovertemplate="Volume: %{x:.1f} mL<br>pH: %{y:.2f}<extra></extra>",
    ),
    secondary_y=False,
)

# Derivative curve — Imprint pos 2 (lavender), log scale reveals shape throughout
fig.add_trace(
    go.Scatter(
        x=volume_ml,
        y=dph_dv_log,
        mode="lines",
        name="dpH/dV",
        line={"color": IMPRINT[1], "width": 2.5, "dash": "dot"},
        hovertemplate="Volume: %{x:.1f} mL<br>dpH/dV: %{y:.3f} mL⁻¹<extra></extra>",
    ),
    secondary_y=True,
)

# Equivalence point marker + vertical reference + annotation
fig.add_vline(x=eq_volume, line_dash="dash", line_color=INK_MUTED, line_width=1.5)
fig.add_trace(
    go.Scatter(
        x=[eq_volume],
        y=[eq_ph],
        mode="markers",
        name="Equivalence Point",
        marker={"size": 14, "color": IMPRINT[4], "symbol": "diamond", "line": {"width": 2, "color": PAGE_BG}},
        showlegend=False,
        hovertemplate="Equivalence Point<br>%{x:.1f} mL, pH %{y:.1f}<extra></extra>",
    ),
    secondary_y=False,
)
fig.add_annotation(
    x=eq_volume,
    y=eq_ph,
    text=f"Equivalence Point<br>{eq_volume:.1f} mL, pH {eq_ph:.1f}",
    showarrow=True,
    arrowhead=2,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    ax=90,
    ay=-60,
    font={"size": 10, "color": INK, "family": "Arial"},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=6,
)

# Region label
fig.add_annotation(
    x=(ea_start + ea_end) / 2,
    y=0.13,
    yref="paper",
    text="Excess Acid Region",
    showarrow=False,
    font={"size": 10, "color": INK_MUTED, "family": "Arial"},
)

# Layout — canvas: width=800 height=450 scale=4 → 3200×1800 px
fig.update_layout(
    autosize=False,
    title={
        "text": "HCl + NaOH Titration · titration-curve · python · plotly · anyplot.ai",
        "font": {"size": 16, "family": "Arial", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial"},
    legend={
        "font": {"size": 10, "family": "Arial", "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 90, "t": 80, "b": 60},
    hovermode="x unified",
)

fig.update_xaxes(
    title={"text": VOLUME, "font": {"size": 12, "family": "Arial", "color": INK}},
    tickfont={"size": 10, "family": "Arial", "color": INK_SOFT},
    showgrid=False,
    showline=True,
    linewidth=1,
    linecolor=INK_SOFT,
    zeroline=False,
    ticks="outside",
    ticklen=5,
    tickcolor=INK_SOFT,
)

fig.update_yaxes(
    title={"text": PH, "font": {"size": 12, "family": "Arial", "color": INK}},
    tickfont={"size": 10, "family": "Arial", "color": INK_SOFT},
    range=PH_AXIS,
    dtick=2,
    showgrid=True,
    gridwidth=1,
    gridcolor=GRID,
    showline=True,
    linewidth=1,
    linecolor=INK_SOFT,
    zeroline=False,
    ticks="outside",
    ticklen=5,
    tickcolor=INK_SOFT,
    secondary_y=False,
)

fig.update_yaxes(
    title={"text": "dpH/dV (mL⁻¹, log)", "font": {"size": 12, "family": "Arial", "color": INK}},
    tickfont={"size": 10, "family": "Arial", "color": INK_SOFT},
    type="log",
    showgrid=False,
    showline=True,
    linewidth=1,
    linecolor=INK_SOFT,
    zeroline=False,
    ticks="outside",
    ticklen=5,
    tickcolor=INK_SOFT,
    secondary_y=True,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
