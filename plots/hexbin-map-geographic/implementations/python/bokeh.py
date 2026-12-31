"""anyplot.ai
hexbin-map-geographic: Hexagonal Binning Map
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import sys


# Remove the script's own directory from sys.path to prevent self-import collision
# (this file is named bokeh.py, which would otherwise shadow the installed bokeh package)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p != "" and os.path.abspath(p) != _script_dir]

import math
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper, WMTSTileSource
from bokeh.plotting import figure
from bokeh.transform import transform
from bokeh.util.hex import axial_to_cartesian, hexbin
from matplotlib.path import Path as LandPath
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Columns: set these to your table's column names
LON = "Longitude"  # role: lon
LAT = "Latitude"  # role: lat

# Manhattan's land outline (lon, lat), kept a little inside the shore so that pickups stay off the water
MANHATTAN = [
    (-74.0120, 40.7060), (-74.0120, 40.7140), (-74.0095, 40.7220), (-74.0070, 40.7300),
    (-74.0045, 40.7400), (-74.0015, 40.7500), (-73.9965, 40.7600), (-73.9930, 40.7700),
    (-73.9880, 40.7790), (-73.9830, 40.7900), (-73.9760, 40.7960), (-73.9460, 40.7960),
    (-73.9620, 40.7600), (-73.9740, 40.7340), (-73.9770, 40.7230), (-73.9800, 40.7130),
    (-73.9890, 40.7100), (-73.9990, 40.7070), (-74.0070, 40.7050), (-74.0110, 40.7040),
]  # fmt: skip
manhattan = LandPath(MANHATTAN)

# Data: simulated NYC taxi pickup GPS coordinates; replace this block with your own table,
# for example df = pd.read_csv("pickups.csv")
np.random.seed(42)

cluster_centers = [
    (-73.984, 40.754),  # Times Square / Midtown
    (-73.965, 40.782),  # Upper West Side
    (-74.005, 40.724),  # SoHo / TriBeCa
    (-73.991, 40.735),  # Greenwich Village
    (-73.951, 40.773),  # Carnegie Hill / Museum Mile
]

lon_list = []
lat_list = []
cluster_sizes = [1402, 1867, 1633, 1386, 1888]  # 8176 pickups in all
for (cx, cy), n in zip(cluster_centers, cluster_sizes, strict=True):
    # draw until n pickups fall on land
    pts = np.empty((0, 2))
    while len(pts) < n:
        cand = np.column_stack([np.random.normal(cx, 0.018, n), np.random.normal(cy, 0.014, n)])
        pts = np.vstack([pts, cand[manhattan.contains_points(cand)]])
    lon_list.extend(pts[:n, 0])
    lat_list.extend(pts[:n, 1])

df = pd.DataFrame({LON: lon_list, LAT: lat_list})

# Plot: reads only df and the constants above
lon = df[LON].to_numpy(dtype=float)
lat = df[LAT].to_numpy(dtype=float)

# Web Mercator projection (EPSG:3857)
K = 6378137.0
merc_x = lon * (K * np.pi / 180.0)
merc_y = np.log(np.tan((90.0 + lat) * np.pi / 360.0)) * K

# Hexagonal binning (size in Web Mercator meters)
hex_size = 320
bins = hexbin(merc_x, merc_y, hex_size)
# Cell centers back in degrees for the tooltip
cell_x, cell_y = axial_to_cartesian(np.array(bins.q), np.array(bins.r), hex_size, "pointytop", 1)
cell_lon = np.degrees(cell_x / K)
cell_lat = np.degrees(2 * np.arctan(np.exp(cell_y / K)) - np.pi / 2)
source = ColumnDataSource(
    data={
        "q": np.array(bins.q),
        "r": np.array(bins.r),
        "counts": np.array(bins.counts),
        "lon": cell_lon,
        "lat": cell_lat,
    }
)

# imprint_seq colormap (fields stops of the current theme: the cells fill the map), 256 even steps for LinearColorMapper
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


imprint_seq = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
mapper = LinearColorMapper(palette=imprint_seq, low=float(bins.counts.min()), high=float(bins.counts.max()))

# Map viewport: the data extent plus a modest pad, widened on the short side so the
# map keeps its true aspect on the square plot area
pad = 1500
cx, cy = (merc_x.min() + merc_x.max()) / 2, (merc_y.min() + merc_y.max()) / 2
half_w = (merc_x.max() - merc_x.min()) / 2 + pad
half_h = (merc_y.max() - merc_y.min()) / 2 + pad
inner_aspect = (2400 - 200 - 330) / (2400 - 110 - 160)  # plot-area width / height in px
half_w, half_h = max(half_w, half_h * inner_aspect), max(half_h, half_w / inner_aspect)
x_range = (float(cx - half_w), float(cx + half_w))
y_range = (float(cy - half_h), float(cy + half_h))

# Title — 51 chars, under 67 baseline, no scaling needed
title = "hexbin-map-geographic · python · bokeh · anyplot.ai"

# Keyless USGS The National Map topographic tiles, the same in both themes and drawn translucent
# over the page color so that the map stays quieter than the data
tile_source = WMTSTileSource(
    url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{Z}/{Y}/{X}",
    attribution="Basemap: USGS The National Map",
    max_zoom=16,
)

# Figure — 2400×2400 square for the tall Manhattan extent, toolbar disabled for exact PNG dimensions
p = figure(
    width=2400,
    height=2400,
    title=title,
    x_axis_label=f"{LON} (°)",
    y_axis_label=f"{LAT} (°)",
    x_axis_type="mercator",
    y_axis_type="mercator",
    x_range=x_range,
    y_range=y_range,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=80,
)

# Geographic base layer
p.add_tile(tile_source, alpha=0.5)
credit = Label(
    x=16,
    y=16,
    x_units="screen",
    y_units="screen",
    text="Basemap: USGS The National Map",
    text_font_size="26pt",
    text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    background_fill_alpha=0.8,
)
p.add_layout(credit)

# Hex tiles
p.hex_tile(
    q="q", r="r", size=hex_size, fill_color=transform("counts", mapper), line_color=None, alpha=0.78, source=source
)

# Hover tooltip
hover = HoverTool(tooltips=[("Taxi Pickups", "@counts"), (LON, "@lon{0.0000}°"), (LAT, "@lat{0.0000}°")], mode="mouse")
p.add_tools(hover)

# Color bar
color_bar = ColorBar(
    color_mapper=mapper,
    location=(0, 0),
    title="Pickup Count",
    title_text_font_size="34pt",
    title_text_font_style="bold",
    title_text_color=INK,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    border_line_color=None,
    width=60,
    padding=30,
    margin=40,
)
p.add_layout(color_bar, "right")

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium Manager resolves the driver automatically
W, H = 2400, 2400
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)

driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
# Override viewport to exact pixel dimensions (bypasses browser-chrome height overhead)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(5)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
