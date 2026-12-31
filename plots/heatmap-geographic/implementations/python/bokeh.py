"""anyplot.ai
heatmap-geographic: Geographic Heatmap for Spatial Density
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os
import sys
import time
from pathlib import Path


# Keep the sibling per-library files in this folder from shadowing real packages
sys.path = [p for p in sys.path if p not in (str(Path(__file__).parent.absolute()), "")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.io import output_file, save  # noqa: E402
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper, WMTSTileSource  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.chrome.options import Options  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
stop_pos = np.array([pos for pos, _ in SEQ_FIELDS])
stop_rgb = np.array([[int(hex_color[i : i + 2], 16) for i in (1, 3, 5)] for _, hex_color in SEQ_FIELDS])
ramp_t = np.linspace(0, 1, 256)
ramp_rgb = np.stack([np.interp(ramp_t, stop_pos, stop_rgb[:, c]) for c in range(3)], axis=1).round().astype(int)
IMPRINT_SEQ256 = [f"#{r:02X}{g:02X}{b:02X}" for r, g, b in ramp_rgb]

# Constants
SIGMA_CELLS = 4  # Gaussian smoothing bandwidth, in grid cells
GRID_CELLS = 200  # density grid resolution along the longer side
PAD_DEGREES = 1.0  # map margin around the data, in degrees
MAX_LAYER_ALPHA = 0.9  # opacity of the density layer at its densest
TILE_ALPHA = 0.55  # opacity of the basemap tiles over the page color
MIN_SUPPORT = 0.15  # cells with less station support than this don't set the color range
FULL_SUPPORT = 0.5  # station support at which the layer is fully opaque
R_EARTH = 20037508.34  # Web Mercator half-circumference, in meters

# Columns: set these to your table's column names
LATITUDE = "Latitude (°)"  # role: latitude
LONGITUDE = "Longitude (°)"  # role: longitude
VALUE = "AQI"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("stations.csv")
rng = np.random.default_rng(42)
n_points = 500
clusters = [(36.5, -121.0, 0.8, 0.5), (34.0, -118.0, 0.6, 0.7), (38.5, -121.5, 0.5, 0.4)]
sizes = [n_points // 3, n_points // 3, n_points - 2 * (n_points // 3)]
# Approximate California coastline (latitude, longitude): stations stay east of it, on land
coast_lat = [32.5, 34.0, 34.5, 35.4, 36.6, 37.8, 38.3, 40.4, 42.0]
coast_lon = [-117.1, -118.5, -120.5, -120.9, -121.9, -122.5, -123.0, -124.4, -124.3]
parts = []
for (lat, lon, s_lat, s_lon), n in zip(clusters, sizes, strict=True):
    draw = pd.DataFrame({LATITUDE: rng.normal(lat, s_lat, 4 * n), LONGITUDE: rng.normal(lon, s_lon, 4 * n)})
    on_land = draw[LONGITUDE] > np.interp(draw[LATITUDE], coast_lat, coast_lon) + 0.1
    parts.append(draw[on_land].head(n))
df = pd.concat(parts, ignore_index=True)
df[VALUE] = rng.exponential(scale=50, size=len(df)) + 20

# Plot: reads only df and the constants above
# Web Mercator coordinates of the stations
df["x"] = df[LONGITUDE] * R_EARTH / 180
df["y"] = np.log(np.tan((90 + df[LATITUDE]) * np.pi / 360)) / np.pi * R_EARTH

# Map extent: the data's bounds plus a margin, in Web Mercator
lon_bounds = np.array([df[LONGITUDE].min() - PAD_DEGREES, df[LONGITUDE].max() + PAD_DEGREES])
lat_bounds = np.array([df[LATITUDE].min() - PAD_DEGREES, df[LATITUDE].max() + PAD_DEGREES])
x_min, x_max = lon_bounds * R_EARTH / 180
y_min, y_max = np.log(np.tan((90 + lat_bounds) * np.pi / 360)) / np.pi * R_EARTH

# Smoothed station counts and smoothed AQI sums; their ratio is the local average AQI
nx = GRID_CELLS
ny = max(2, round(GRID_CELLS * (y_max - y_min) / (x_max - x_min)))
bins = [np.linspace(x_min, x_max, nx + 1), np.linspace(y_min, y_max, ny + 1)]
counts, _, _ = np.histogram2d(df["x"], df["y"], bins=bins)
totals, _, _ = np.histogram2d(df["x"], df["y"], bins=bins, weights=df[VALUE])
smooth_counts = gaussian_filter(counts, SIGMA_CELLS)
smooth_totals = gaussian_filter(totals, SIGMA_CELLS)
support = smooth_counts / smooth_counts.max()  # how many stations stand behind each cell, 0 to 1
mean_aqi = np.divide(smooth_totals, smooth_counts, out=np.zeros_like(smooth_totals), where=smooth_counts > 1e-9)

# Density layer as RGBA: color from the local average AQI, opacity rising from zero with station support
trusted = mean_aqi[support > MIN_SUPPORT]
low, high = trusted.min(), trusted.max()
level = np.clip((mean_aqi - low) / (high - low), 0, 1)
rgba = np.zeros((*level.shape, 4), dtype=np.uint8)
for channel in range(3):
    rgba[..., channel] = np.interp(level, stop_pos, stop_rgb[:, channel]).round()
rgba[..., 3] = (255 * MAX_LAYER_ALPHA * np.clip(support / FULL_SUPPORT, 0, 1) ** 0.8).round()
layer = np.ascontiguousarray(rgba.transpose(1, 0, 2)).view(np.uint32).reshape(ny, nx)
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=low, high=high)

p = figure(
    width=3200,
    height=1800,
    x_range=(x_min, x_max),
    y_range=(y_min, y_max),
    x_axis_type="mercator",
    y_axis_type="mercator",
    match_aspect=True,
    toolbar_location=None,
    title="California AQI Monitoring · heatmap-geographic · python · bokeh · anyplot.ai",
    x_axis_label=LONGITUDE,
    y_axis_label=LATITUDE,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Basemap: USGS The National Map topographic tiles, translucent over the page color in both themes
p.add_tile(
    WMTSTileSource(
        url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{Z}/{Y}/{X}",
        attribution="Basemap: USGS The National Map",
    ),
    alpha=TILE_ALPHA,
)

p.image_rgba(image=[layer], x=x_min, y=y_min, dw=x_max - x_min, dh=y_max - y_min)
p.add_layout(
    Label(
        x=20,
        y=20,
        x_units="screen",
        y_units="screen",
        text="Basemap: USGS The National Map",
        text_font_size="26pt",
        text_color=INK_SOFT,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.8,
    )
)

# Monitoring stations, hover shows the AQI reading
stations = p.scatter(
    x="x",
    y="y",
    source=ColumnDataSource(df),
    size=6,
    color=IMPRINT_PALETTE[0],
    line_color=INK,
    line_width=1,
    alpha=0.35,
    legend_label="Monitoring stations",
)
p.add_tools(
    HoverTool(
        renderers=[stations],
        tooltips=[
            (VALUE, f"@{{{VALUE}}}{{0.0}}"),
            ("Lat / Lon", f"@{{{LATITUDE}}}{{0.00}}° / @{{{LONGITUDE}}}{{0.00}}°"),
        ],
    )
)

color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=BasicTicker(),
    label_standoff=16,
    border_line_color=None,
    location=(0, 0),
    title="AQI (local average)",
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    width=50,
    background_fill_color=PAGE_BG,
)
p.add_layout(color_bar, "right")

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.title.text_font_size = "50pt"
p.title.text_color = INK
for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.major_label_text_font_size = "34pt"
    axis.axis_label_text_color = INK
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = INK_SOFT
for grid in (p.xgrid, p.ygrid):
    grid.grid_line_color = INK
    grid.grid_line_alpha = 0.10

p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

# Save HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html", title="Geographic Heatmap for Spatial Density")
save(p)

W, H = 3200, 1800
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
time.sleep(3)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(1)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
