"""anyplot.ai
polar-basic: Basic Polar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint marks ramp (sequential): the ordered speed bins take discrete steps of it, low to high
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
DIRECTION = "Wind direction"  # role: theta
FREQUENCY = "Frequency"  # role: radius
SPEED_BIN = "Wind speed"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Wind rose: observed wind direction & speed at a coastal weather station
np.random.seed(42)
n_obs = 2000
compass_dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
prevailing_deg = 247.5  # WSW is the prevailing direction at this station

direction_rad = np.random.vonmises(np.radians(prevailing_deg), kappa=2.0, size=n_obs)
direction_deg = np.degrees(direction_rad) % 360
dir_idx = ((direction_deg + 11.25) // 22.5).astype(int) % 16

alignment = np.clip(np.cos(direction_rad - np.radians(prevailing_deg)), 0, 1)
speed = np.random.gamma(shape=2.2, scale=6.0, size=n_obs) * (0.6 + 0.6 * alignment)

speed_bins = ["0-10 km/h", "10-20 km/h", "20-30 km/h", "30+ km/h"]
speed_bin_idx = np.clip(np.digitize(speed, [10, 20, 30]), 0, 3)

counts = np.zeros((16, 4))
np.add.at(counts, (dir_idx, speed_bin_idx), 1)
df = pd.DataFrame(
    {
        DIRECTION: np.repeat(compass_dirs, len(speed_bins)),
        SPEED_BIN: speed_bins * len(compass_dirs),
        FREQUENCY: (counts / n_obs * 100).ravel(),
    }
)

# Plot
directions = df[DIRECTION].unique()
stack_total = df.groupby(DIRECTION, sort=False)[FREQUENCY].sum()
radial_max = int(np.ceil(stack_total.max() / 5) * 5)
radial_tickvals = list(range(5, radial_max + 5, 5))
# Fold the axis label into the outermost tick text so it never overlaps the tick values
radial_ticktext = [f"{v}%" for v in radial_tickvals]
radial_ticktext[-1] = f"{FREQUENCY} {radial_ticktext[-1]}"

speed_colors = sample_colorscale(SEQ_MARKS, np.linspace(0, 1, df[SPEED_BIN].nunique()))

fig = go.Figure()
for i, (label, rows) in enumerate(df.groupby(SPEED_BIN, sort=False)):
    fig.add_trace(
        go.Barpolar(
            r=rows[FREQUENCY],
            theta=rows[DIRECTION],
            name=str(label),
            marker={"color": speed_colors[i], "line": {"color": PAGE_BG, "width": 1}},
            hovertemplate=f"<b>%{{theta}}</b><br>{label}: %{{r:.1f}}%<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    barmode="stack",
    title={
        "text": "polar-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    polar={
        "bgcolor": PAGE_BG,
        "radialaxis": {
            "visible": True,
            "range": [0, radial_max],
            "tickmode": "array",
            "tickvals": radial_tickvals,
            "ticktext": radial_ticktext,
            "tickfont": {"size": 10, "color": INK_SOFT},
            "gridcolor": GRID,
            "gridwidth": 0.5,
            "linecolor": INK_SOFT,
            "linewidth": 1,
            "angle": 56.25,
        },
        "angularaxis": {
            "categoryarray": directions,
            "categoryorder": "array",
            "direction": "clockwise",
            "rotation": 90,
            "tickfont": {"size": 10, "color": INK_SOFT},
            "gridcolor": GRID,
            "gridwidth": 0.5,
            "linecolor": INK_SOFT,
            "linewidth": 0.75,
        },
    },
    legend={
        "title": {"text": SPEED_BIN, "font": {"size": 10, "color": INK_SOFT}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.08,
    },
    paper_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 60, "r": 60, "t": 90, "b": 90},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
