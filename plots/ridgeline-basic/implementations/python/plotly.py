"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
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
OVERLAP = 0.5  # share of a ridge's height that the next ridge climbs into
RIDGE_SCALE = 0.12  # height of the tallest point of every ridge
TAIL_SHARE = 0.04  # a ridge ends where its density falls below this share of its peak

# Columns: set these to your table's column names
MONTH = "Month"  # role: group
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
month_names = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
base_temps = [-2, 0, 5, 12, 18, 23, 26, 25, 20, 13, 6, 1]
rows = []
for i, month in enumerate(month_names):
    std = 4 if i in [2, 3, 8, 9] else 3
    rows.append(pd.DataFrame({MONTH: month, TEMPERATURE: np.random.normal(base_temps[i], std, 200)}))
df = pd.concat(rows, ignore_index=True)

# Plot
groups = list(df[MONTH].unique())
x_lo = np.floor(df[TEMPERATURE].min() - 4)
x_hi = np.ceil(df[TEMPERATURE].max() + 4)
x_range = np.linspace(x_lo, x_hi, 400)
colors = plotly.colors.sample_colorscale(SEQ_MARKS, [i / max(len(groups) - 1, 1) for i in range(len(groups))])
step = (1 - OVERLAP) * RIDGE_SCALE
baselines = [idx * step for idx in range(len(groups))]

fig = go.Figure()

# Draw last group first so the first group sits at the bottom and covers the ridge behind it
for idx in reversed(range(len(groups))):
    group = groups[idx]
    density = gaussian_kde(df.loc[df[MONTH] == group, TEMPERATURE].dropna())(x_range)
    density = density / density.max() * RIDGE_SCALE
    y_offset = baselines[idx]

    # End the ridge where its density becomes negligible, so no flat tail runs across neighbours
    support = np.flatnonzero(density > TAIL_SHARE * RIDGE_SCALE)
    x_curve = x_range[support[0] : support[-1] + 1]
    y_curve = density[support[0] : support[-1] + 1] + y_offset

    # Fill: closed polygon with an invisible edge, so only the shaded area shows
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([[x_curve[0]], x_curve, [x_curve[-1]]]),
            y=np.concatenate([[y_offset], y_curve, [y_offset]]),
            fill="toself",
            fillcolor=colors[idx],
            line={"width": 0},
            mode="lines",
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Outline: the density curve only
    fig.add_trace(
        go.Scatter(
            x=x_curve,
            y=y_curve,
            mode="lines",
            line={"color": LINE_EDGE, "width": 1.5},
            showlegend=False,
            hovertemplate=f"{group}<br>{TEMPERATURE}: %{{x:.1f}}<extra></extra>",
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
        "title": {"text": TEMPERATURE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [x_lo, x_hi],
        "gridcolor": GRID,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": baselines,
        "ticktext": groups,
        "showgrid": False,
        "zeroline": False,
        "range": [-0.15 * RIDGE_SCALE, baselines[-1] + RIDGE_SCALE * 1.1],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 90, "r": 40, "t": 70, "b": 55},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
