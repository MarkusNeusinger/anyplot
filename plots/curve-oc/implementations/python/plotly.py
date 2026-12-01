"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: remove this script's directory from sys.path so that
# "import plotly" resolves to the installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import binom


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AQL = 0.02  # acceptable quality level
LTPD = 0.08  # lot tolerance percent defective
DASHES = ["solid", "dash", "dot"]  # redundant line-style encoding, cycled per plan
SHADE_ALPHA = 0.15 if THEME == "light" else 0.30  # keeps the risk fills visible on the dark page

# Columns: set these to your table's column names
FRACTION_DEFECTIVE = "Fraction Defective (p)"  # role: fraction_defective
P_ACCEPT = "Probability of Acceptance"  # role: probability_acceptance
SAMPLE_PLAN = "Sampling Plans"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
grid = np.union1d(np.linspace(0, 0.20, 200), [AQL, LTPD])
plans = [(50, 1), (100, 2), (150, 3)]  # (sample size n, acceptance number c)
df = pd.concat(
    [
        pd.DataFrame({FRACTION_DEFECTIVE: grid, P_ACCEPT: binom.cdf(c, n, grid), SAMPLE_PLAN: f"n={n}, c={c}"})
        for n, c in plans
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
fig = go.Figure()

# OC curves with distinct line styles for redundant encoding
for i, (plan, rows) in enumerate(df.groupby(SAMPLE_PLAN, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=rows[FRACTION_DEFECTIVE],
            y=rows[P_ACCEPT],
            mode="lines",
            name=str(plan),
            line={"color": IMPRINT_PALETTE[i], "width": 3, "dash": DASHES[i % len(DASHES)]},
            hovertemplate=(f"<b>{plan}</b><br>Fraction defective: %{{x:.3f}}<br>P(accept): %{{y:.3f}}<extra></extra>"),
        )
    )

# Risk readings on the first plan, taken from its curve in df
first = df[df[SAMPLE_PLAN] == df[SAMPLE_PLAN].iloc[0]]
curve_x = first[FRACTION_DEFECTIVE].to_numpy()
curve_y = first[P_ACCEPT].to_numpy()
prob_accept_aql = float(np.interp(AQL, curve_x, curve_y))
alpha = 1 - prob_accept_aql
beta = float(np.interp(LTPD, curve_x, curve_y))

# Producer's risk shading (area between P(accept) and 1.0 up to AQL)
p_mask = curve_x <= AQL
fig.add_trace(
    go.Scatter(
        x=np.concatenate([curve_x[p_mask], curve_x[p_mask][::-1]]),
        y=np.concatenate([curve_y[p_mask], np.ones(p_mask.sum())]),
        fill="toself",
        fillcolor=f"rgba(0,158,115,{SHADE_ALPHA})",
        line={"width": 0},
        name=f"Producer's risk α = {alpha:.3f}",
        hoverinfo="skip",
        showlegend=True,
    )
)

# Consumer's risk shading (area from 0 to the OC curve beyond LTPD)
c_mask = curve_x >= LTPD
fig.add_trace(
    go.Scatter(
        x=np.concatenate([curve_x[c_mask], curve_x[c_mask][::-1]]),
        y=np.concatenate([np.zeros(c_mask.sum()), curve_y[c_mask][::-1]]),
        fill="toself",
        fillcolor=f"rgba(174,48,48,{SHADE_ALPHA})",
        line={"width": 0},
        name=f"Consumer's risk β = {beta:.3f}",
        hoverinfo="skip",
        showlegend=True,
    )
)

# Producer's risk diamond marker at AQL
fig.add_trace(
    go.Scatter(
        x=[AQL],
        y=[prob_accept_aql],
        mode="markers+text",
        marker={"size": 14, "color": IMPRINT_PALETTE[0], "symbol": "diamond", "line": {"color": PAGE_BG, "width": 2}},
        text=[f"α={alpha:.3f}"],
        textposition="top right",
        textfont={"size": 12, "color": IMPRINT_PALETTE[0]},
        showlegend=False,
        hovertemplate=(
            f"<b>Producer's Risk (α)</b><br>"
            f"At AQL = {AQL}<br>"
            f"P(accept) = {prob_accept_aql:.3f}<br>"
            f"α = {alpha:.3f}<extra></extra>"
        ),
    )
)

# Consumer's risk diamond marker at LTPD — matte red for semantic "bad lot accepted"
fig.add_trace(
    go.Scatter(
        x=[LTPD],
        y=[beta],
        mode="markers+text",
        marker={"size": 14, "color": IMPRINT_PALETTE[4], "symbol": "diamond", "line": {"color": PAGE_BG, "width": 2}},
        text=[f"β={beta:.3f}"],
        textposition="top right",
        textfont={"size": 12, "color": IMPRINT_PALETTE[4]},
        showlegend=False,
        hovertemplate=(f"<b>Consumer's Risk (β)</b><br>At LTPD = {LTPD}<br>P(accept) = {beta:.3f}<extra></extra>"),
    )
)

# AQL and LTPD reference lines with labels just above the plot area top (y = 1)
for name, value in (("AQL", AQL), ("LTPD", LTPD)):
    fig.add_shape(type="line", x0=value, x1=value, y0=0, y1=1, line={"color": INK_MUTED, "width": 1.5, "dash": "dash"})
    fig.add_annotation(
        x=value, y=1, yshift=10, text=f"<b>{name}={value}</b>", showarrow=False, font={"size": 10, "color": INK_SOFT}
    )

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "curve-oc · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        "x": 0.5,
        "y": 0.98,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": FRACTION_DEFECTIVE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "range": [0, df[FRACTION_DEFECTIVE].max()],
        "dtick": 0.02,
        "tickformat": ".2f",
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_MUTED,
        "spikedash": "dot",
    },
    yaxis={
        "title": {"text": P_ACCEPT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 0.5,
        "range": [-0.02, 1.06],
        "zeroline": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "dtick": 0.2,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": INK_MUTED,
        "spikedash": "dot",
    },
    legend={
        "title": {"text": SAMPLE_PLAN, "font": {"size": 10, "color": INK_SOFT}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.99,
        "y": 0.98,
        "xanchor": "right",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    hovermode="x unified",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 80, "r": 40, "t": 50, "b": 60},
    width=800,
    height=450,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
