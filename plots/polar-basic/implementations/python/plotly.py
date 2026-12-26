""" anyplot.ai
polar-basic: Basic Polar Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette position 1
BRAND = "#009E73"

# Columns: set these to your table's column names
BEARING = "Bearing (degrees)"  # role: theta
DISTANCE = "Distance (nautical miles)"  # role: radius

# Data: replace this block with your own table, for example df = pd.read_csv("ships.csv")
# 24 invented ships seen from a lightship, strung along two shipping lanes
rng = np.random.default_rng(7)
n_lane = 12
northwest_lane = rng.normal(315, 7, n_lane)
south_lane = rng.normal(180, 6, n_lane)
distance = np.concatenate([np.linspace(1.4, 11.5, n_lane), np.linspace(0.8, 10.6, n_lane)])
distance = np.round(distance + rng.normal(0, 0.35, 2 * n_lane), 1).clip(0.8, 11.5)
distance[n_lane - 1] = 11.5  # outermost ship of the northwest lane
df = pd.DataFrame({BEARING: np.round(np.concatenate([northwest_lane, south_lane])) % 360, DISTANCE: distance})

# Plot
ring_step = 2
ring_max = int(np.ceil(df[DISTANCE].max() / ring_step) * ring_step)
ring_values = list(range(ring_step, ring_max + ring_step, ring_step))
# Ring numbers sit at the middle of the empty sector (no ships between 30 and 120 degrees)
label_angle = 75

compass = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]

fig = go.Figure(
    go.Scatterpolar(
        r=df[DISTANCE],
        theta=df[BEARING],
        mode="markers",
        marker={"color": BRAND, "size": 9, "opacity": 0.85, "line": {"color": PAGE_BG, "width": 0.8}},
        hovertemplate="Bearing %{theta:.0f}°<br>%{r:.1f} nautical miles<extra></extra>",
        showlegend=False,
    )
)

# Upright ring numbers as a text trace: the radial axis would tilt them along its line
fig.add_trace(
    go.Scatterpolar(
        r=[v - 0.55 for v in ring_values],
        theta=[label_angle] * len(ring_values),
        mode="text",
        text=[str(v) for v in ring_values],
        textfont={"size": 12, "color": INK_SOFT},
        hoverinfo="skip",
        showlegend=False,
    )
)

fig.update_layout(
    autosize=False,
    title={
        "text": "Ship Distance from a Lightship (nautical miles) · polar-basic · python · plotly · anyplot.ai",
        "font": {"size": 12, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    polar={
        "bgcolor": PAGE_BG,
        "radialaxis": {
            "range": [0, ring_max],
            "tickmode": "array",
            "tickvals": ring_values,
            "showticklabels": False,
            "showline": False,
            "showgrid": True,
            "gridcolor": GRID,
            "gridwidth": 1,
            "angle": label_angle,
        },
        "angularaxis": {
            "tickmode": "array",
            "tickvals": list(range(0, 360, 45)),
            "ticktext": compass,
            "direction": "clockwise",
            "rotation": 90,
            "tickfont": {"size": 13, "color": INK},
            "showgrid": True,
            "gridcolor": GRID,
            "gridwidth": 1,
            "linecolor": GRID,
        },
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    hoverlabel={"bgcolor": PAGE_BG, "font": {"color": INK}},
    margin={"l": 40, "r": 40, "t": 50, "b": 30},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(
    f"plot-{THEME}.html",
    include_plotlyjs="cdn",
    default_width="600px",
    default_height="600px",
    config={"responsive": False},
)
