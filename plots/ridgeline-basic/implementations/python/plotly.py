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


# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
LINE_EDGE = "rgba(26,26,23,0.35)" if THEME == "light" else "rgba(240,239,232,0.35)"

# Column names (axis titles read from these)
MONTH = "Month"  # role: group
TEMPERATURE = "Temperature (°C)"  # role: value

# Constants
RIDGE_SCALE = 0.12  # peak height of one ridge in y units
OVERLAP = 0.5  # fraction of a ridge's height covered by the next one
SUPPORT_CUTOFF = 0.04  # a ridge is drawn where its density exceeds this share of its peak

# Data: monthly temperature readings (Northern hemisphere); replace with your own table,
# for example df = pd.read_csv("temperatures.csv")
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
n_groups = len(groups)
x_min, x_max = df[TEMPERATURE].min() - 5, df[TEMPERATURE].max() + 5  # NaN-aware by pandas default
x_range = np.linspace(x_min, x_max, 400)

# Imprint ramp (brand green -> blue) sampled across the chronological ridges
imprint_seq = [[0.0, IMPRINT_PALETTE[0]], [1.0, IMPRINT_PALETTE[2]]]
colors = plotly.colors.sample_colorscale(imprint_seq, [i / max(n_groups - 1, 1) for i in range(n_groups)])

fig = go.Figure()

# Add ridges December-to-January (back-to-front) so January sits at the bottom,
# each foreground ridge partially occluding the one behind it
for idx in reversed(range(n_groups)):
    month = groups[idx]
    temps = df.loc[df[MONTH] == month, TEMPERATURE].dropna()

    kde = gaussian_kde(temps)
    density = kde(x_range)
    density = density / density.max() * RIDGE_SCALE
    y_offset = idx * (1 - OVERLAP) * RIDGE_SCALE

    # Crop each ridge to where its own density is non-negligible (>4% of
    # its peak) instead of plotting across the full shared x_range. The KDE
    # tails are asymptotically flat near zero, so evaluating every ridge
    # over the same wide range produced long near-baseline lines that cut
    # straight through neighboring ridges' fills.
    support = np.flatnonzero(density > SUPPORT_CUTOFF * RIDGE_SCALE)
    lo = max(support[0] - 1, 0)
    hi = min(support[-1] + 1, len(x_range) - 1)
    x_curve = x_range[lo : hi + 1]
    y_fill = density[lo : hi + 1] + y_offset

    # Fill trace: closed polygon (curve + flat baseline return path) with an
    # invisible line so only the shaded area shows, not the baseline itself.
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([[x_curve[0]], x_curve, [x_curve[-1]]]),
            y=np.concatenate([[y_offset], y_fill, [y_offset]]),
            fill="toself",
            fillcolor=colors[idx],
            line={"width": 0},
            mode="lines",
            name=month,
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Outline trace: only the density curve itself, cropped to its own
    # support, so neighboring ridges aren't crossed by a baseline line.
    fig.add_trace(
        go.Scatter(
            x=x_curve,
            y=y_fill,
            mode="lines",
            line={"color": LINE_EDGE, "width": 1.5},
            showlegend=False,
            hovertemplate=f"{month}<br>Temperature: %{{x:.1f}}°C<extra></extra>",
        )
    )

# Y-tick positions aligned to ridge peaks (same idx-based offset as the traces above)
y_ticks = [idx * (1 - OVERLAP) * RIDGE_SCALE + RIDGE_SCALE * 0.4 for idx in range(n_groups)]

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
        "range": [x_min, x_max],
        "gridcolor": GRID,
        "showgrid": True,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "", "font": {"size": 12}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": y_ticks,
        "ticktext": groups,
        "showgrid": False,
        "zeroline": False,
        "range": [-0.02, max(y_ticks) + RIDGE_SCALE * 0.7],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 90, "r": 40, "t": 70, "b": 55},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
