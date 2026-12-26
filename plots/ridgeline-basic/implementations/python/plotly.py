"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.colors
import plotly.graph_objects as go
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
LINE_EDGE = "rgba(26,26,23,0.35)" if THEME == "light" else "rgba(240,239,232,0.35)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (ordered months), stops per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
RIDGE_PEAK = 2.6  # height of the tallest ridge, in row spacings
KDE_BANDWIDTH = 0.3  # smoothing of every density curve (share of the data's spread)

# Columns: set these to your table's column names
BLOCK = "Departure time"  # role: group
DELAY = "Train delay (min)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("delays.csv")
rng = np.random.default_rng(7)
blocks = [
    "05:00–07:00",
    "07:00–09:00",
    "09:00–11:00",
    "11:00–13:00",
    "13:00–15:00",
    "15:00–17:00",
    "17:00–19:00",
    "19:00–21:00",
    "21:00–23:00",
    "23:00–01:00",
]
trains = [140, 250, 170, 110, 150, 200, 280, 190, 120, 90]
medians = [3.0, 4.6, 3.6, 3.2, 3.8, 4.8, 6.5, 4.2, 3.4, 3.0]
rows = []
for block, n, median in zip(blocks, trains, medians, strict=True):
    delays = rng.gamma(1.15, 1.0, n)
    delays = np.where(rng.random(n) < 0.08, delays + rng.exponential(3.5, n), delays)
    delays = delays * median / np.median(delays)
    rows.append(pd.DataFrame({BLOCK: block, DELAY: delays}))
df = pd.concat(rows, ignore_index=True)

# Plot
groups = list(df[BLOCK].unique())
colors = plotly.colors.sample_colorscale(SEQ_MARKS, [i / max(len(groups) - 1, 1) for i in range(len(groups))])

# One density scale for all ridges: the tallest peak is RIDGE_PEAK row spacings high (spacing = 1)
curves = []
for group in groups:
    delays = df.loc[df[BLOCK] == group, DELAY].dropna()
    x_curve = np.linspace(0, delays.max(), 2000)
    curves.append((x_curve, gaussian_kde(delays, bw_method=KDE_BANDWIDTH)(x_curve)))
scale = RIDGE_PEAK / max(density.max() for _, density in curves)

# First group on top, so baselines count down and lower ridges sit in front
baselines = [len(groups) - 1 - idx for idx in range(len(groups))]
y_top = max(baseline + density.max() * scale for baseline, (_, density) in zip(baselines, curves, strict=True))

fig = go.Figure()

# Draw the top ridge first so every lower ridge covers the one behind it
for idx, group in enumerate(groups):
    x_curve, density = curves[idx]
    y_curve = density * scale + baselines[idx]
    x_outline = np.concatenate([[0], x_curve, [x_curve[-1]]])
    y_outline = np.concatenate([[baselines[idx]], y_curve, [baselines[idx]]])

    # Page-colored line just outside the outline, to separate the ridge from the one behind it
    fig.add_trace(
        go.Scatter(
            x=x_outline,
            y=y_outline,
            mode="lines",
            line={"color": PAGE_BG, "width": 5, "shape": "spline", "smoothing": 0.6, "simplify": False},
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Fill: closed polygon with an invisible edge
    fig.add_trace(
        go.Scatter(
            x=x_outline,
            y=y_outline,
            fill="toself",
            fillcolor=colors[idx],
            line={"width": 0, "simplify": False},
            mode="lines",
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Outline: the density curve with its step at 0 and at the longest delay
    fig.add_trace(
        go.Scatter(
            x=x_outline,
            y=y_outline,
            mode="lines",
            line={"color": LINE_EDGE, "width": 1.5, "simplify": False},
            showlegend=False,
            hovertemplate=f"{group}<br>{DELAY}: %{{x:.1f}}<extra></extra>",
        )
    )

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "ridgeline-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": DELAY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [0, df[DELAY].max() * 1.03],
        "gridcolor": GRID,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": BLOCK, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": baselines,
        "ticktext": groups,
        "showgrid": False,
        "zeroline": False,
        "range": [-0.3, y_top + 0.3],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 110, "r": 40, "t": 70, "b": 55},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
