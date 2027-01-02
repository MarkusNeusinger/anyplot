""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: plotly 7.1.0 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
import sys


# Prevent this file from shadowing the installed plotly package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from plotly.colors import sample_colorscale  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint marks ramp: wind speed is single-polarity (0 -> max) and colors the arrows on the page
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
SCALE_FACTOR = 0.32  # longest arrow, in data units (a bit under the grid spacing)
HEAD_FRAC = 0.3  # arrow head length as a share of the arrow's own length

# Columns: set these to your table's column names
X_POS = "X position (km)"  # role: x
Y_POS = "Y position (km)"  # role: y
U_WIND = "Eastward wind (m/s)"  # role: u
V_WIND = "Northward wind (m/s)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Cyclonic wind vortex over a 4x4 km coastal grid (u = -y, v = x, scaled to storm speeds)
grid = np.linspace(-2, 2, 13)
X, Y = np.meshgrid(grid, grid)
df = pd.DataFrame({X_POS: X.flatten(), Y_POS: Y.flatten(), U_WIND: -Y.flatten() * 10.0, V_WIND: X.flatten() * 10.0})

# Plot: reads only df and the constants above
magnitude = np.hypot(df[U_WIND], df[V_WIND])
speed_label = "Wind speed (m/s)"
max_speed = magnitude.max()

# Arrow length is strictly proportional to speed on one shared scale; a zero vector has no arrow.
# Each arrow is its own trace (shaft, head, and points along the shaft for hovering), colored by speed.
# Rows with a missing or zero vector are left out (a NaN comparison is False).
moving = df[magnitude > 0]
arrow_speed = magnitude[moving.index]
arrow_colors = sample_colorscale(SEQ_MARKS, list(arrow_speed / max_speed))
fig = go.Figure()
for x0, y0, u, v, speed, color in zip(
    moving[X_POS], moving[Y_POS], moving[U_WIND], moving[V_WIND], arrow_speed, arrow_colors, strict=True
):
    dx, dy = u / max_speed * SCALE_FACTOR, v / max_speed * SCALE_FACTOR
    x1, y1 = x0 + dx, y0 + dy
    head = HEAD_FRAC * np.array([dx, dy])
    wing = HEAD_FRAC * 0.5 * np.array([-dy, dx])
    shaft_t = np.linspace(0, 1, 6)
    xs = list(x0 + shaft_t * dx) + [x1 - head[0] + wing[0], x1, x1 - head[0] - wing[0]]
    ys = list(y0 + shaft_t * dy) + [y1 - head[1] + wing[1], y1, y1 - head[1] - wing[1]]
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"width": 2, "color": color},
            customdata=[[x0, y0, speed]] * len(xs),
            hovertemplate="x: %{customdata[0]:.2f} km<br>y: %{customdata[1]:.2f} km"
            "<br>speed: %{customdata[2]:.1f} m/s<extra></extra>",
            showlegend=False,
        )
    )

# Invisible helper trace that only carries the color bar for the arrow colors
fig.add_trace(
    go.Scatter(
        x=[df[X_POS].iloc[0]],
        y=[df[Y_POS].iloc[0]],
        mode="markers",
        hoverinfo="skip",
        marker={
            "size": 0.1,
            "opacity": 0,
            "color": [0.0],
            "cmin": 0,
            "cmax": max_speed,
            "colorscale": SEQ_MARKS,
            "colorbar": {
                "title": {"text": speed_label, "font": {"size": 12, "color": INK}, "side": "right"},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "thickness": 16,
                "outlinewidth": 0,
                "len": 0.8,
            },
            "showscale": True,
        },
    )
)

# Title fontsize scales linearly with length off the 67-char / 16px baseline
title = "Cyclonic Wind Vortex · quiver-basic · python · plotly · anyplot.ai"
ratio = 67 / len(title) if len(title) > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

# Axis limits: data extent plus room for the arrows at the edge
pad = SCALE_FACTOR
x_range = [df[X_POS].min() - pad, df[X_POS].max() + pad]
y_range = [df[Y_POS].min() - pad, df[Y_POS].max() + pad]

# 600x600 px at scale 4 -> 2400x2400: a field with equal axes takes the square canvas
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5},
    xaxis={
        "title": {"text": X_POS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": x_range,
        "showgrid": True,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": Y_POS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": y_range,
        "showgrid": True,
        "gridcolor": GRID,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "scaleanchor": "x",
        "scaleratio": 1,
        "constrain": "domain",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 70, "r": 10, "t": 50, "b": 50},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
