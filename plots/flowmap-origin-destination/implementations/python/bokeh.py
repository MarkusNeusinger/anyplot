"""anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# This file is named bokeh.py — remove its directory from sys.path so that
# `import bokeh` resolves to the installed package, not this file itself.
sys.path = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper, Range1d, Title, WMTSTileSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored lines on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EARTH_RADIUS = 6378137  # Web Mercator (EPSG:3857) sphere radius in metres
ARC_BOW = 0.3  # Bezier control-point offset as a share of the chord length
MAX_ARC_WIDTH = 22  # line width in px of the largest flow; width is proportional to flow


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
ORIGIN = "Origin port"  # role: origin_name
DEST = "Destination port"  # role: dest_name
ORIGIN_LAT = "Origin latitude"  # role: origin_lat
ORIGIN_LON = "Origin longitude"  # role: origin_lon
DEST_LAT = "Destination latitude"  # role: dest_lat
DEST_LON = "Destination longitude"  # role: dest_lon
FLOW = "Volume (thousand TEU per year)"  # role: flow

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
ports = {
    "Shanghai": (31.2304, 121.4737),
    "Singapore": (1.3521, 103.8198),
    "Rotterdam": (51.9225, 4.4792),
    "Los Angeles": (33.7490, -118.2437),
    "Dubai": (25.2048, 55.2708),
    "Hong Kong": (22.3193, 114.1694),
    "Hamburg": (53.5511, 9.9937),
    "New York": (40.7128, -74.0060),
    "Tokyo": (35.6762, 139.6503),
    "Sydney": (-33.8688, 151.2093),
}
flow_pairs = [
    ("Shanghai", "Los Angeles", 850),
    ("Shanghai", "Rotterdam", 720),
    ("Singapore", "Rotterdam", 580),
    ("Singapore", "Dubai", 490),
    ("Hong Kong", "Los Angeles", 620),
    ("Hong Kong", "Hamburg", 410),
    ("Rotterdam", "New York", 530),
    ("Dubai", "Singapore", 380),
    ("Tokyo", "Los Angeles", 270),
    ("Tokyo", "Shanghai", 470),
    ("Shanghai", "Singapore", 650),
    ("Los Angeles", "New York", 420),
    ("Sydney", "Singapore", 340),
    ("Sydney", "Shanghai", 290),
    ("Hamburg", "New York", 310),
    ("Rotterdam", "Dubai", 280),
    ("New York", "Rotterdam", 390),
    ("Dubai", "Hamburg", 260),
]
df = pd.DataFrame(
    {
        ORIGIN: [o for o, _, _ in flow_pairs],
        DEST: [d for _, d, _ in flow_pairs],
        ORIGIN_LAT: [ports[o][0] for o, _, _ in flow_pairs],
        ORIGIN_LON: [ports[o][1] for o, _, _ in flow_pairs],
        DEST_LAT: [ports[d][0] for _, d, _ in flow_pairs],
        DEST_LON: [ports[d][1] for _, d, _ in flow_pairs],
        FLOW: [f for _, _, f in flow_pairs],
    }
)


# Plot: reads only df and the constants above
def mercator_x(lon):
    return np.radians(lon) * EARTH_RADIUS


def mercator_y(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)) * EARTH_RADIUS


x0, y0 = mercator_x(df[ORIGIN_LON].to_numpy()), mercator_y(df[ORIGIN_LAT].to_numpy())
x1, y1 = mercator_x(df[DEST_LON].to_numpy()), mercator_y(df[DEST_LAT].to_numpy())

# Quadratic Bezier arcs. The control point sits to the left of the direction of travel,
# so the two directions of a route bow to opposite sides of the chord and stay apart.
t = np.linspace(0, 1, 60)[:, None]
cx = (x0 + x1) / 2 - (y1 - y0) * ARC_BOW
cy = (y0 + y1) / 2 + (x1 - x0) * ARC_BOW
arc_x = ((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t**2 * x1).T
arc_y = ((1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t**2 * y1).T

flow = df[FLOW].to_numpy(dtype=float)
flow_min, flow_max = np.nanmin(flow), np.nanmax(flow)
span = (flow_max - flow_min) or 1.0
color_mapper = LinearColorMapper(
    palette=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], low=flow_min, high=flow_max
)
arc_source = ColumnDataSource(
    {
        "xs": list(arc_x),
        "ys": list(arc_y),
        ORIGIN: df[ORIGIN].astype(str).tolist(),
        DEST: df[DEST].astype(str).tolist(),
        FLOW: flow,
        "line_width": MAX_ARC_WIDTH * flow / flow_max,
        "line_color": [ramp_color(SEQ_MARKS, (v - flow_min) / span) for v in flow],
    }
)

# Ports: every distinct origin or destination, once
port_table = pd.concat(
    [
        df[[ORIGIN, ORIGIN_LAT, ORIGIN_LON]].set_axis(["name", "lat", "lon"], axis=1),
        df[[DEST, DEST_LAT, DEST_LON]].set_axis(["name", "lat", "lon"], axis=1),
    ]
).drop_duplicates("name")
port_source = ColumnDataSource(
    {
        "x": mercator_x(port_table["lon"].to_numpy()),
        "y": mercator_y(port_table["lat"].to_numpy()),
        "name": port_table["name"].astype(str).tolist(),
        "lat": port_table["lat"].to_numpy(),
        "lon": port_table["lon"].to_numpy(),
    }
)

# Map extent from the arcs (their bows included), with a margin
x_lo, x_hi = arc_x.min(), arc_x.max()
y_lo, y_hi = arc_y.min(), arc_y.max()
pad_x, pad_y = (x_hi - x_lo) * 0.04, (y_hi - y_lo) * 0.08

# USGS The National Map topographic tiles: no dark variant, so the same tiles are drawn
# translucent over the page color in both themes and the map stays quieter than the data
tile_url = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{Z}/{Y}/{X}"

p = figure(
    width=3200,
    height=1800,
    title="flowmap-origin-destination · python · bokeh · anyplot.ai",
    x_axis_type="mercator",
    y_axis_type="mercator",
    x_axis_label="Longitude",
    y_axis_label="Latitude",
    x_range=Range1d(x_lo - pad_x, x_hi + pad_x),
    y_range=Range1d(y_lo - pad_y, y_hi + pad_y),
    match_aspect=True,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)
TILE_ALPHA = 0.45 if THEME == "light" else 0.27  # quieter basemap on the dark page so thin olive arcs stay visible
p.add_tile(WMTSTileSource(url=tile_url, max_zoom=8), alpha=TILE_ALPHA)

arcs = p.multi_line(
    xs="xs",
    ys="ys",
    source=arc_source,
    line_width="line_width",
    line_color="line_color",
    line_alpha=0.6,
    line_cap="round",
)
ports_r = p.scatter(
    x="x",
    y="y",
    source=port_source,
    size=26,
    color=IMPRINT_PALETTE[0],
    line_color=INK,
    line_width=3,
    alpha=1.0,
    legend_label="Ports",
)

p.add_tools(
    HoverTool(renderers=[arcs], tooltips=[("Route", f"@{{{ORIGIN}}} → @{{{DEST}}}"), (FLOW, f"@{{{FLOW}}}{{,}}")]),
    HoverTool(renderers=[ports_r], tooltips=[("Port", "@name"), ("Lat", "@lat{0.00}°"), ("Lon", "@lon{0.00}°")]),
)

p.add_layout(
    Title(
        text="Illustrative volumes, not published statistics. Every arc bends to the left of its direction of travel.",
        text_font_size="30pt",
        text_font_style="normal",
        text_color=INK_SOFT,
    ),
    "above",
)
p.add_layout(
    Label(
        x=14,
        y=12,
        x_units="screen",
        y_units="screen",
        text="Basemap: USGS The National Map",
        text_font_size="26pt",
        text_color=INK,
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.8,
        border_line_color=None,
    )
)

# Style: theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_font_size = "50pt"
p.title.text_color = INK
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
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

p.add_layout(
    ColorBar(
        color_mapper=color_mapper,
        title=FLOW,
        title_text_font_size="34pt",
        title_text_color=INK,
        title_standoff=20,
        major_label_text_font_size="30pt",
        major_label_text_color=INK_SOFT,
        label_standoff=20,
        width=40,
        padding=20,
        background_fill_color=PAGE_BG,
        bar_line_color=INK_SOFT,
        border_line_color=INK_SOFT,
    ),
    "right",
)

# Save HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
