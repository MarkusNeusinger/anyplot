"""anyplot.ai
contour-basic: Basic Contour Plot
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint diverging colormap: matte-red (low) → PAGE_BG (zero) → blue (high)
imprint_div = [[0.0, "#AE3030"], [0.5, PAGE_BG], [1.0, "#4467A3"]]

# Constants
LEVEL_STEP = 2  # hPa between isolines

# Columns: set these to your table's column names
LON = "Longitude Offset (°E)"  # role: x
LAT = "Latitude Offset (°N)"  # role: y
PRESSURE = "Pressure Anomaly (hPa)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("grid.csv")
# Regional surface pressure anomaly (hPa deviation from 1013 hPa): one row per grid point
lon = np.linspace(-6, 6, 90)
lat = np.linspace(-4, 4, 70)
lon_grid, lat_grid = np.meshgrid(lon, lat)
anticyclone = 14.0 * np.exp(-((lon_grid + 2.5) ** 2 / 4.0 + lat_grid**2 / 2.5))
cyclone = -12.0 * np.exp(-((lon_grid - 2.5) ** 2 / 3.5 + lat_grid**2 / 2.0))
df = pd.DataFrame({LON: lon_grid.ravel(), LAT: lat_grid.ravel(), PRESSURE: (anticyclone + cyclone).ravel()})

# Plot
grid = df.dropna(subset=[LON, LAT]).pivot(index=LAT, columns=LON, values=PRESSURE)
level_top = np.ceil(np.nanmax(np.abs(grid.to_numpy())) / LEVEL_STEP) * LEVEL_STEP

# Title fontsize scaled by character count
title = "contour-basic · python · plotly · anyplot.ai"
title_fontsize = round(16 * (67 / len(title) if len(title) > 67 else 1.0))

fig = go.Figure()

fig.add_trace(
    go.Contour(
        x=grid.columns,
        y=grid.index,
        z=grid.to_numpy(),
        colorscale=imprint_div,
        zmid=0,
        contours={
            "showlabels": True,
            "labelfont": {"size": 10, "color": INK},
            "coloring": "fill",
            "start": -level_top,
            "end": level_top,
            "size": LEVEL_STEP,
        },
        colorbar={
            "title": {"text": PRESSURE, "font": {"size": 12, "color": INK}, "side": "right"},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 18,
            "len": 0.85,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderwidth": 1,
        },
        line={"width": 1.5, "color": INK_SOFT},
    )
)

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": LON, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": GRID,
    },
    yaxis={
        "title": {"text": LAT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": GRID,
    },
    margin={"l": 80, "r": 100, "t": 80, "b": 60},
    font={"color": INK},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
