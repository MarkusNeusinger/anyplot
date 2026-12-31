"""anyplot.ai
map-route-path: Route Path Map
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-11
"""

import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# bokeh.py shadows the installed bokeh package when Python adds this file's
# directory to sys.path[0]; remove it so imports resolve to the package.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _here]
del _here

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, Label, LinearColorMapper, Title, WMTSTileSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
CREDIT = "Basemap: USGS The National Map"

# Imprint palette (position 1 is the route and start color)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks, as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns
LAT = "Latitude"  # role: lat
LON = "Longitude"  # role: lon
SEQUENCE = "Waypoint"  # role: sequence

# Data: simulated hiking trail GPS track (Rocky Mountain National Park); replace with your own table
np.random.seed(42)
n_points = 200
t = np.linspace(0, 1, n_points)
# Heading swings around north-east so the trail climbs in switchbacks, with small wobble
heading = np.radians(55) + np.radians(70) * np.sin(2 * np.pi * 4.5 * t) + np.random.normal(0, 0.12, n_points)
step = 0.00032 * (1 + np.random.normal(0, 0.15, n_points))
lat_path = 40.343 + np.cumsum(step * np.sin(heading))
lon_path = -105.683 + np.cumsum(step * np.cos(heading)) / np.cos(np.radians(40.35))
# GPS recording noise, about 3 m
lat_path += np.random.normal(0, 0.00003, n_points)
lon_path += np.random.normal(0, 0.00004, n_points)
df = pd.DataFrame({SEQUENCE: np.arange(1, n_points + 1), LAT: lat_path, LON: lon_path})

# Plot
# Convert lat/lon to Web Mercator for tile compatibility
k = 20037508.34 / 180
df["x"] = df[LON] * k
df["y"] = np.log(np.tan((90 + df[LAT]) * np.pi / 360)) / (np.pi / 180) * k

# Progress percentage (0-100) drives both dot coloring and the colorbar
progress = (df[SEQUENCE] - df[SEQUENCE].min()) / (df[SEQUENCE].max() - df[SEQUENCE].min()) * 100
df["progress"] = progress
mapper = LinearColorMapper(palette=[ramp_color(SEQ_MARKS, v / 255) for v in range(256)], low=0, high=100)

source = ColumnDataSource(df)

# Figure
W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    x_axis_type="mercator",
    y_axis_type="mercator",
    x_axis_label=LON,
    y_axis_label=LAT,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=200,  # extra room for the colorbar + tick labels
)

# Title
title_obj = Title(
    text="Rocky Mountain Trail · map-route-path · python · bokeh · anyplot.ai", text_font_size="50pt", text_color=INK
)
p.add_layout(title_obj, "above")

# USGS topographic tiles, the same in both themes, translucent over the page color so the map stays quieter than the route
p.add_tile(
    WMTSTileSource(
        url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{Z}/{Y}/{X}",
        attribution="",
        max_zoom=14,
    ),
    alpha=0.5,
)
p.add_layout(
    Label(
        x=14,
        y=14,
        x_units="screen",
        y_units="screen",
        text=CREDIT,
        text_font_size="28pt",
        text_color=INK_SOFT,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.85,
    )
)

# Route line — Imprint position 1
p.line(x="x", y="y", source=source, line_width=5, line_color=IMPRINT_PALETTE[0], line_alpha=0.9)

# Waypoints with Imprint ramp showing trail progression
p.scatter(
    x="x",
    y="y",
    source=source,
    size=12,
    fill_color={"field": "progress", "transform": mapper},
    line_color=PAGE_BG,
    line_width=1.5,
    alpha=0.85,
)

# Start marker — Imprint position 1 (large circle)
start_src = ColumnDataSource(data={"x": [df["x"].iloc[0]], "y": [df["y"].iloc[0]]})
p.scatter(
    x="x",
    y="y",
    source=start_src,
    size=46,
    fill_color=IMPRINT_PALETTE[0],
    line_color=PAGE_BG,
    line_width=3,
    legend_label="Start",
)

# End marker — Imprint position 2 (large square)
end_src = ColumnDataSource(data={"x": [df["x"].iloc[-1]], "y": [df["y"].iloc[-1]]})
p.scatter(
    x="x",
    y="y",
    source=end_src,
    size=46,
    fill_color=IMPRINT_PALETTE[1],
    line_color=PAGE_BG,
    line_width=3,
    marker="square",
    legend_label="End",
)

# Colorbar decoding the Imprint ramp: green at the trail start, through blue, to deep purple (light) or pale blue (dark) at the end
color_bar = ColorBar(
    color_mapper=mapper,
    label_standoff=16,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    title="Trail progress (%)",
    title_text_font_size="30pt",
    title_text_color=INK,
    background_fill_color=PAGE_BG,
    bar_line_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    width=40,
)
p.add_layout(color_bar, "right")

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Slightly more visible grid on the near-black dark basemap
grid_alpha = 0.06 if THEME == "light" else 0.09
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = grid_alpha
p.ygrid.grid_line_alpha = grid_alpha

# Legend
p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 70
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium 4 / Selenium Manager)
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly and paint the page in the theme color (no white edge line)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
