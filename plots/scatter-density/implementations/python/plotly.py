""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks: low density recedes, high density stands out
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
PREDICTED = "Predicted finish time (min)"  # role: x
ACTUAL = "Actual finish time (min)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("marathon.csv")
np.random.seed(42)
n_runners = 4000
predicted = 150 + np.random.gamma(9, 9.5, n_runners)
actual = predicted + np.random.normal(3, 7, n_runners)
hit_wall = np.random.rand(n_runners) < 0.12
actual[hit_wall] += np.random.exponential(22, hit_wall.sum())
negative_split = np.random.rand(n_runners) < 0.03
actual[negative_split] -= np.random.exponential(12, negative_split.sum())
df = pd.DataFrame({PREDICTED: predicted.round(1), ACTUAL: actual.round(1)})

# Plot: reads only df and the constants above
points = df[[PREDICTED, ACTUAL]].dropna()
xy = points.to_numpy(dtype=float).T
scaled = (xy - xy.mean(axis=1, keepdims=True)) / xy.std(axis=1, keepdims=True)
density = gaussian_kde(scaled)(scaled)
order = np.argsort(density)
points = points.iloc[order]
density = density[order]

lo = np.nanmin(xy)
hi = np.nanmax(xy)
pad = (hi - lo) * 0.03
axis_range = [lo - pad, hi + pad]

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=axis_range,
        y=axis_range,
        mode="lines",
        line={"color": INK_SOFT, "width": 2, "dash": "dash"},
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=points[PREDICTED],
        y=points[ACTUAL],
        mode="markers",
        marker={
            "size": 5,
            "color": density,
            "colorscale": SEQ_MARKS,
            "opacity": 1,
            "line": {"width": 0},
            "colorbar": {
                "title": {"text": "Point density (KDE)", "side": "right", "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "outlinewidth": 0,
                "thickness": 16,
                "len": 0.85,
                "tickformat": ".2f",
            },
        },
        hovertemplate=f"{PREDICTED}: %{{x}}<br>{ACTUAL}: %{{y}}<br>Density: %{{marker.color:.3f}}<extra></extra>",
        showlegend=False,
    )
)

# Label the 1:1 line near its upper end, in data coordinates derived from the range
label_at = axis_range[0] + (axis_range[1] - axis_range[0]) * 0.86
fig.add_annotation(
    x=label_at,
    y=label_at,
    text="1:1 line (actual = predicted)",
    showarrow=False,
    textangle=-45,
    yshift=14,
    xshift=-14,
    font={"size": 11, "color": INK_SOFT},
)

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
    title={
        "text": "scatter-density · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": PREDICTED, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": axis_range,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "showline": True,
        "ticks": "",
    },
    yaxis={
        "title": {"text": ACTUAL, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": axis_range,
        "scaleanchor": "x",
        "scaleratio": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "showline": True,
        "ticks": "",
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
