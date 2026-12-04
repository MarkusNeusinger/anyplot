""" anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
c_acid = 0.1
v_acid = 25.0
c_base = 0.1
volume_ml = np.unique(
    np.concatenate([np.linspace(0.0, 24.0, 80), np.linspace(24.0, 26.0, 31), np.linspace(26.0, 50.0, 50)])
)
excess = (c_acid * v_acid - c_base * volume_ml) / 1000.0
total_vol = (v_acid + volume_ml) / 1000.0
with np.errstate(divide="ignore"):  # the exact equivalence point has excess 0; it is set to 7 below
    ph = np.where(
        np.abs(excess) < 1e-10,
        7.0,
        np.where(excess > 0, -np.log10(np.abs(excess) / total_vol), 14.0 + np.log10(np.abs(excess) / total_vol)),
    )
df = pd.DataFrame({VOLUME: volume_ml, PH: np.clip(ph, 0, 14)})

# Plot
# Derivative — log-scaled on secondary axis to reveal both the spike and subtle
# pre/post-equivalence variation (linear scale compressed everything to near zero)
dph_dv = np.gradient(df[PH].to_numpy(), df[VOLUME].to_numpy())
dph_dv_log = np.clip(dph_dv, 1e-4, None)

# Equivalence point: the steepest point of the curve
eq_idx = int(np.argmax(dph_dv))
eq_volume = float(df[VOLUME].iloc[eq_idx])
eq_ph = float(df[PH].iloc[eq_idx])

# Excess acid region — gradual pH change zone before the steep transition
# Strong acid-base titrations have no true buffer capacity, so it is not called one
ea_start, ea_end = 0.2 * eq_volume, 0.8 * eq_volume
ea_mask = (df[VOLUME] >= ea_start) & (df[VOLUME] <= ea_end)

# Figure
fig = make_subplots(specs=[[{"secondary_y": True}]])

# Excess acid region shading
ea_v = df.loc[ea_mask, VOLUME].to_numpy()
ea_p = df.loc[ea_mask, PH].to_numpy()
fig.add_trace(
    go.Scatter(
        x=np.concatenate([ea_v, ea_v[::-1]]),
        y=np.concatenate([ea_p, np.zeros(len(ea_p))]),
        fill="toself",
        fillcolor=f"rgba(68,103,163,{0.10 if THEME == 'light' else 0.25})",
        line={"width": 0},
        name="Excess Acid Region",
        hoverinfo="skip",
    ),
    secondary_y=False,
)

# pH curve — Imprint pos 1 (brand green), always first series
fig.add_trace(
    go.Scatter(
        x=df[VOLUME],
        y=df[PH],
        mode="lines",
        name=PH,
        line={"color": IMPRINT_PALETTE[0], "width": 3.0},
        hovertemplate="Volume: %{x:.1f} mL<br>pH: %{y:.2f}<extra></extra>",
    ),
    secondary_y=False,
)

# Derivative curve — Imprint pos 2 (lavender), log scale reveals shape throughout
fig.add_trace(
    go.Scatter(
        x=df[VOLUME],
        y=dph_dv_log,
        mode="lines",
        name="dpH/dV",
        line={"color": IMPRINT_PALETTE[1], "width": 2.5, "dash": "dot"},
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
        marker={"size": 14, "color": IMPRINT_PALETTE[4], "symbol": "diamond", "line": {"width": 2, "color": PAGE_BG}},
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
    y=df.loc[ea_mask, PH].min() / 2,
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
    range=[0, 14],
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
    dtick=1,
    minor={"showgrid": False, "ticks": ""},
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
