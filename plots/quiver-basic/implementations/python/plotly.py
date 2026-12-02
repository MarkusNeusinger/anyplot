""" anyplot.ai
quiver-basic: Basic Quiver Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys


# Prevent this file from shadowing the installed plotly package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.figure_factory as ff  # noqa: E402
import plotly.graph_objects as go  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: brand green is the first (and here, only) categorical color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
# Imprint marks ramp: wind speed is single-polarity (0 -> max) and colors points on the page
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
SCALE_FACTOR = 0.32  # longest arrow, in data units (a bit under the grid spacing)
MIN_LENGTH_FRAC = 0.18  # floor so calm-centre arrows stay visible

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
safe_magnitude = magnitude.where(magnitude > 0, 1.0)

# Arrow length is proportional to relative magnitude on one shared scale, with a small floor
length_frac = MIN_LENGTH_FRAC + (1 - MIN_LENGTH_FRAC) * magnitude / magnitude.max()
u_norm = df[U_WIND] / safe_magnitude * length_frac * SCALE_FACTOR
v_norm = df[V_WIND] / safe_magnitude * length_frac * SCALE_FACTOR

fig = ff.create_quiver(
    df[X_POS], df[Y_POS], u_norm, v_norm, scale=1, arrow_scale=0.3, line={"width": 2, "color": BRAND}
)

# Scatter points at the arrow bases carry the wind-speed color and the color bar
fig.add_trace(
    go.Scatter(
        x=df[X_POS],
        y=df[Y_POS],
        mode="markers",
        marker={
            "size": 6,
            "opacity": 0.65,
            "color": magnitude,
            "colorscale": SEQ_MARKS,
            "colorbar": {
                "title": {"text": speed_label, "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "thickness": 16,
                "outlinewidth": 0,
                "len": 0.8,
            },
            "showscale": True,
        },
        hovertemplate="x: %{x:.2f} km<br>y: %{y:.2f} km<br>speed: %{marker.color:.2f} m/s<extra></extra>",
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
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": Y_POS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": y_range,
        "showgrid": True,
        "gridcolor": GRID,
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "linecolor": INK_SOFT,
        "scaleanchor": "x",
        "scaleratio": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 80, "r": 70, "t": 60, "b": 60},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
