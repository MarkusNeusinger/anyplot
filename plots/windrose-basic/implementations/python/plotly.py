""" anyplot.ai
windrose-basic: Wind Rose Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks (speed bins take even steps of it)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
DIR_LABELS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]  # compass sectors, clockwise from north
SPEED_EDGES = [0, 3, 6, 9, 12]  # lower edges of the speed bins (m/s); the last bin is open-ended
LABEL_FROM = 10  # smallest ring that carries a percent label

# Columns: set these to your table's column names
DIRECTION = "Wind direction (deg)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Daily-average wind readings from a coastal monitoring mast, 3-year record
np.random.seed(42)
n_observations = 1095
direction_weights = np.array([0.05, 0.05, 0.08, 0.10, 0.12, 0.20, 0.25, 0.15])  # N, NE, E, SE, S, SW, W, NW
sector = np.random.choice(8, size=n_observations, p=direction_weights)
speed_scale = np.array([4.5, 4.5, 5.0, 5.0, 5.5, 7.0, 8.0, 6.0])  # m/s; the strongest winds come from SW and W
df = pd.DataFrame(
    {
        DIRECTION: (sector * 45 + np.random.uniform(-20, 20, n_observations)) % 360,
        SPEED: np.random.weibull(2.0, n_observations) * speed_scale[sector],
    }
)

# Plot: reads only df and the constants above
n_dir = len(DIR_LABELS)
n_speed = len(SPEED_EDGES)
speed_labels = [f"{SPEED_EDGES[i]}-{SPEED_EDGES[i + 1]} m/s" for i in range(n_speed - 1)] + [f">{SPEED_EDGES[-1]} m/s"]
# Speed is an ordered magnitude: even steps of the full Imprint marks ramp, weakest to strongest
speed_colors = sample_colorscale(SEQ_MARKS, [i / (n_speed - 1) for i in range(n_speed)])

# Sectors are centred on their compass label (N covers 337.5-22.5 degrees)
obs = df.dropna(subset=[DIRECTION, SPEED])
dir_idx = np.floor(((obs[DIRECTION] + 180 / n_dir) % 360) / (360 / n_dir)).astype(int)
speed_idx = np.digitize(obs[SPEED], SPEED_EDGES[1:])
counts = np.zeros((n_dir, n_speed))
np.add.at(counts, (dir_idx, speed_idx), 1)
frequencies_pct = counts / len(obs) * 100
r_max = np.ceil(frequencies_pct.sum(axis=1).max() / 5) * 5
ring_values = np.arange(5, r_max + 1, 5)  # rings every 5 %; only the larger ones are labelled

# Create wind rose using barpolar
fig = go.Figure()

# Add traces for each speed bin (stacked from inside to outside)
for s in range(n_speed):
    r_values = frequencies_pct[:, s]

    fig.add_trace(
        go.Barpolar(
            r=r_values,
            theta=DIR_LABELS,
            name=speed_labels[s],
            marker_color=speed_colors[s],
            marker_line_color=PAGE_BG,
            marker_line_width=0.5,
            hovertemplate=f"<b>%{{theta}}</b><br>{speed_labels[s]}: %{{r:.2f}}%<extra></extra>",
        )
    )

# Update layout for proper stacking and styling
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "windrose-basic · python · plotly · anyplot.ai",
        "font": {"size": 15, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    polar={
        "hole": 0,
        "bargap": 0.08,
        "radialaxis": {
            "visible": True,
            "showticklabels": True,
            "tickfont": {"size": 11, "color": INK_SOFT},
            "ticksuffix": "%",
            "angle": 67.5,  # the boundary between the N and NE sectors
            "tickangle": 67.5,  # cancels the axis angle so the labels stand upright
            "tickmode": "array",
            "tickvals": ring_values,
            "ticktext": [f"{v:g}%" if v >= LABEL_FROM else "" for v in ring_values],
            "range": [0, r_max * 1.06],  # the outer frame circle stays clear of the last ring label
            "showline": False,
            "gridcolor": GRID,
        },
        "angularaxis": {
            "tickfont": {"size": 16, "color": INK},
            "direction": "clockwise",
            "rotation": 90,
            "categoryorder": "array",
            "categoryarray": DIR_LABELS,
            "gridcolor": GRID,
            "linecolor": INK_SOFT,
        },
        "bgcolor": PAGE_BG,
    },
    legend={
        "title": {"text": "Wind Speed", "font": {"size": 12, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.5,
        "y": -0.08,
        "xanchor": "center",
        "yanchor": "top",
        "orientation": "h",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    annotations=[
        {
            "text": "Wind from each direction<br>(% of days)",
            "xref": "paper",
            "yref": "paper",
            "x": 0.02,
            "y": 0.985,
            "xanchor": "left",
            "yanchor": "top",
            "showarrow": False,
            "align": "left",
            "font": {"size": 12, "color": INK},
        }
    ],
    barmode="stack",
    margin={"l": 40, "r": 40, "t": 60, "b": 90},
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
