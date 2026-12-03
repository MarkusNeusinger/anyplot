"""anyplot.ai
elbow-curve: Elbow Curve for K-Means Clustering
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-10
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: position 1 for the curve, position 2 for the elbow highlight
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
K_VALUES = "Number of clusters (k)"  # role: k_values
INERTIA = "Within-cluster sum of squares (inertia)"  # role: inertia

# Data: replace this block with your own table, for example df = pd.read_csv("inertia.csv")
# Synthetic customer behaviour sample drawn around 4 centres, clustered with K-means for k = 1..12
points, _ = make_blobs(n_samples=600, centers=4, n_features=2, cluster_std=2.2, center_box=(-12, 12), random_state=42)
ks = np.arange(1, 13)
df = pd.DataFrame(
    {K_VALUES: ks, INERTIA: [KMeans(n_clusters=int(k), n_init=10, random_state=42).fit(points).inertia_ for k in ks]}
)

# Plot: reads only df and the constants above
# Elbow = the point farthest from the chord joining the first and last point, on min-max scaled axes
scaled_x = (df[K_VALUES] - df[K_VALUES].min()) / (df[K_VALUES].max() - df[K_VALUES].min())
scaled_y = (df[INERTIA] - df[INERTIA].min()) / (df[INERTIA].max() - df[INERTIA].min())
chord_gap = (1 - scaled_x) - scaled_y  # vertical distance from the line (0, 1) -> (1, 0)
elbow = df.iloc[int(np.argmax(chord_gap.to_numpy()))]
elbow_k = int(elbow[K_VALUES])
y_pad = (df[INERTIA].max() - df[INERTIA].min()) * 0.06

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=df[K_VALUES],
        y=df[INERTIA],
        mode="lines+markers",
        name="Inertia",
        line={"color": IMPRINT_PALETTE[0], "width": 3},
        marker={"size": 10, "color": IMPRINT_PALETTE[0], "line": {"color": PAGE_BG, "width": 1.5}},
        hovertemplate="k=%{x}<br>Inertia=%{y:,.0f}<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=[elbow[K_VALUES]],
        y=[elbow[INERTIA]],
        mode="markers",
        name=f"Elbow (k={elbow_k})",
        marker={"size": 16, "color": IMPRINT_PALETTE[1], "line": {"color": INK, "width": 2}},
        hovertemplate=f"Elbow k={elbow_k}<br>Inertia=%{{y:,.0f}}<extra></extra>",
    )
)
fig.add_annotation(
    x=elbow[K_VALUES],
    y=elbow[INERTIA],
    text=f"Elbow: k = {elbow_k}",
    showarrow=True,
    arrowhead=2,
    arrowwidth=1.5,
    arrowcolor=INK_SOFT,
    ax=55,
    ay=-45,
    font={"size": 12, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=5,
)

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 90, "r": 40, "t": 60, "b": 60},
    title={
        "text": "elbow-curve · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    font={"color": INK},
    xaxis={
        "title": {"text": K_VALUES, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "linear",
        "tick0": df[K_VALUES].min(),
        "dtick": 1,
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": INERTIA, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [df[INERTIA].min() - y_pad, df[INERTIA].max() + y_pad],
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=True,
    legend={
        "x": 0.97,
        "y": 0.95,
        "xanchor": "right",
        "yanchor": "top",
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
