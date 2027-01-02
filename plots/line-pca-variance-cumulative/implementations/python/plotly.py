""" anyplot.ai
line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
"""

import sys


sys.path = sys.path[1:]  # prevent this file from shadowing the installed plotly package

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import load_wine
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette — data colors are theme-independent
BRAND = "#009E73"  # position 1 — cumulative variance line (always first series)
ELBOW_COLOR = "#C475FD"  # position 2 — elbow marker accent
AMBER = "#DDCC77"  # semantic anchor — 90% warning threshold
RED = "#AE3030"  # position 5 — 95% critical threshold

# Constants
THRESHOLDS = (90, 95)  # percent of variance to retain, the reference lines of the spec

# Columns: set these to your table's column names
N_COMPONENTS = "Principal Component"  # role: n_components
VARIANCE_RATIO = "Explained variance ratio"  # role: explained_variance_ratio

# Data: replace this block with your own table, for example df = pd.read_csv("pca.csv")
wine = load_wine()
pca = PCA().fit(StandardScaler().fit_transform(wine.data))
df = pd.DataFrame(
    {N_COMPONENTS: np.arange(1, len(pca.explained_variance_ratio_) + 1), VARIANCE_RATIO: pca.explained_variance_ratio_}
)

# Plot: reads only df and the constants above
n_components = df[N_COMPONENTS].to_numpy()
individual_pct = df[VARIANCE_RATIO].to_numpy() * 100
cumulative_variance = np.cumsum(individual_pct)

# Threshold crossings: first component count that reaches each threshold
low_threshold, high_threshold = THRESHOLDS
reaches_low = bool((cumulative_variance >= low_threshold).any())
reaches_high = bool((cumulative_variance >= high_threshold).any())
threshold_90_comp = int(n_components[np.argmax(cumulative_variance >= low_threshold)])
threshold_95_comp = int(n_components[np.argmax(cumulative_variance >= high_threshold)])

# Elbow: the point farthest above the straight line joining the curve's first and last points
chord = np.interp(n_components, [n_components[0], n_components[-1]], [cumulative_variance[0], cumulative_variance[-1]])
elbow_idx = int(np.argmax(cumulative_variance - chord))
elbow_comp = int(n_components[elbow_idx])
elbow_var = float(cumulative_variance[elbow_idx])

title = "line-pca-variance-cumulative · python · plotly · anyplot.ai"

# Bar fill is a little stronger on the dark page so the small components stay visible
bar_alpha = 0.30 if THEME == "light" else 0.45
bar_fill = f"rgba(68,103,163,{bar_alpha})"
bar_edge = "rgba(68,103,163,0.55)"

fig = go.Figure()

# Individual variance bars (secondary context)
fig.add_trace(
    go.Bar(
        x=n_components,
        y=individual_pct,
        marker={"color": bar_fill, "line": {"width": 1, "color": bar_edge}},
        name="Individual variance",
        hovertemplate="PC%{x}<br>Individual: %{y:.1f}%<extra></extra>",
    )
)

# Cumulative variance line — primary series (Imprint position 1)
fig.add_trace(
    go.Scatter(
        x=n_components,
        y=cumulative_variance,
        mode="lines+markers",
        line={"color": BRAND, "width": 4, "shape": "spline"},
        marker={"size": 12, "color": BRAND, "line": {"width": 2, "color": PAGE_BG}},
        name="Cumulative variance",
        hovertemplate="PC%{x}<br>Cumulative: %{y:.1f}%<extra></extra>",
    )
)

# Dummy traces so threshold lines appear in the legend
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="lines",
        line={"color": AMBER, "width": 2.5, "dash": "dash"},
        name=f"{low_threshold}% threshold",
    )
)
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="lines",
        line={"color": RED, "width": 2.5, "dash": "dash"},
        name=f"{high_threshold}% threshold",
    )
)

# Horizontal threshold lines — placed on opposite sides to avoid label crowding
fig.add_hline(
    y=low_threshold,
    line_dash="dash",
    line_color=AMBER,
    line_width=2.5,
    annotation_text=f"{low_threshold}%",
    annotation_position="bottom right",
    annotation_font={"size": 14, "color": INK_SOFT},
)
fig.add_hline(
    y=high_threshold,
    line_dash="dash",
    line_color=RED,
    line_width=2.5,
    annotation_text=f"{high_threshold}%",
    annotation_position="top left",
    annotation_font={"size": 14, "color": RED},
)

# Vertical drop lines from threshold crossings to x-axis
if reaches_low:
    fig.add_shape(
        type="line",
        x0=threshold_90_comp,
        x1=threshold_90_comp,
        y0=0,
        y1=low_threshold,
        line={"color": AMBER, "width": 1.5, "dash": "dot"},
    )
if reaches_high:
    fig.add_shape(
        type="line",
        x0=threshold_95_comp,
        x1=threshold_95_comp,
        y0=0,
        y1=high_threshold,
        line={"color": RED, "width": 1.5, "dash": "dot"},
    )

# Elbow marker — diamond outline for visual distinction
fig.add_trace(
    go.Scatter(
        x=[elbow_comp],
        y=[elbow_var],
        mode="markers",
        marker={"size": 22, "color": ELEVATED_BG, "line": {"width": 3, "color": ELBOW_COLOR}, "symbol": "diamond"},
        showlegend=False,
        hovertemplate=f"Elbow: PC{elbow_comp}<br>Cumulative: {elbow_var:.1f}%<extra></extra>",
    )
)

# Elbow annotation with arrow
fig.add_annotation(
    x=elbow_comp,
    y=elbow_var,
    text=f"<b>Elbow</b> — PC{elbow_comp}<br>{elbow_var:.0f}% variance",
    showarrow=True,
    arrowhead=2,
    arrowsize=1.4,
    arrowwidth=1.8,
    arrowcolor=ELBOW_COLOR,
    ax=70,
    ay=80,
    font={"size": 12, "color": ELBOW_COLOR},
    bgcolor=ELEVATED_BG,
    bordercolor=ELBOW_COLOR,
    borderwidth=1.5,
    borderpad=5,
)

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": N_COMPONENTS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "linear",
        "tick0": n_components[0],
        "dtick": 1,
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Explained Variance (%)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, cumulative_variance.max() * 1.05],
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "zeroline": False,
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.98,
        "xanchor": "right",
        "y": 0.55,
        "yanchor": "middle",
        "itemclick": False,
        "itemdoubleclick": False,
    },
    font={"color": INK},
    margin={"t": 60, "b": 60, "l": 80, "r": 40},
    bargap=0.4,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
