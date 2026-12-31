""" anyplot.ai
map-tile-background: Map with Tile Background
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-31
"""

import base64
import importlib
import io
import math
import os
import re
import sys

import cairosvg
import pandas as pd
import requests
from PIL import Image


# Remove cwd from path to avoid importing this file instead of the pygal library
_cwd = sys.path[0] if sys.path and sys.path[0] else None
if _cwd:
    sys.path.remove(_cwd)
_pygal = importlib.import_module("pygal")
_style_mod = importlib.import_module("pygal.style")
if _cwd:
    sys.path.insert(0, _cwd)

Style = _style_mod.Style

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic exception: temperature carries a strong cold -> blue, mild -> green, hot -> red expectation
BAND_COLORS = [IMPRINT_PALETTE[2], IMPRINT_PALETTE[0], IMPRINT_PALETTE[4]]  # cool, mild, warm
BAND_LIMITS = [12, 22]  # annual mean in deg C that separates cool | mild | warm
BAND_NAMES = ["Annual mean < 12 °C", "Annual mean 12–22 °C", "Annual mean > 22 °C"]
DOT_SIZES = [16, 20, 24]  # redundant size encoding per band, aids color-vision accessibility
# Basemap: USGS The National Map topographic tiles (public domain, no key), Web Mercator
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_ZOOM = 5
TILE_SIZE = 256
TILE_ALPHA = 0.6  # tiles drawn translucent over the page color, so the map stays quieter than the data
CREDIT = "Basemap: USGS The National Map"
EARTH_R = 6378137.0  # Web Mercator sphere radius in meters
PLOT_ASPECT = 2.5  # width / height of pygal's plot area at this canvas and these margins
PYGAL_PAD = 0.02  # pygal widens each axis range by this share of its span on both sides


def to_mercator(lon, lat):
    """Web Mercator meters (x, y) of a longitude and latitude in degrees."""
    return EARTH_R * math.radians(lon), EARTH_R * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def from_mercator(x, y):
    """Longitude and latitude in degrees of Web Mercator meters."""
    return math.degrees(x / EARTH_R), math.degrees(2 * math.atan(math.exp(y / EARTH_R)) - math.pi / 2)


# Columns: set these to your table's column names
LAT = "Latitude (°)"  # role: lat
LON = "Longitude (°)"  # role: lon
TEMP = "Annual mean temperature (°C)"  # role: value
STATION = "Station"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("stations.csv")
# US weather monitoring network, mean annual surface temperatures
df = pd.DataFrame(
    {
        STATION: [
            "Seattle",
            "Portland",
            "San Francisco",
            "Los Angeles",
            "Phoenix",
            "Denver",
            "Dallas",
            "Houston",
            "Minneapolis",
            "Chicago",
            "Detroit",
            "Atlanta",
            "Miami",
            "Washington DC",
            "New York",
            "Boston",
            "Nashville",
            "New Orleans",
            "Kansas City",
            "Salt Lake City",
            "Las Vegas",
            "Albuquerque",
            "Memphis",
            "Charlotte",
            "Tampa",
        ],
        LAT: [47.6, 45.5, 37.8, 34.1, 33.4, 39.7, 32.8, 29.8, 44.9, 41.9, 42.3, 33.7, 25.8]
        + [38.9, 40.7, 42.4, 36.2, 30.0, 39.1, 40.8, 36.2, 35.1, 35.1, 35.2, 28.0],
        LON: [-122.3, -122.7, -122.4, -118.2, -112.1, -104.9, -96.8, -95.4, -93.2, -87.6, -83.0, -84.4, -80.2]
        + [-77.0, -74.0, -71.1, -86.8, -90.1, -94.6, -111.9, -115.2, -106.7, -90.0, -80.8, -82.5],
        TEMP: [11.0, 12.0, 13.5, 19.0, 24.0, 10.5, 19.5, 21.5, 7.5, 9.5, 8.5, 17.5, 25.0]
        + [13.5, 12.5, 10.0, 15.5, 21.5, 12.5, 11.5, 21.0, 14.5, 18.0, 16.0, 23.5],
    }
)

# Plot: reads only df and the constants above
# Positions in Web Mercator meters, so the tile image and the points share one coordinate system
xy = [to_mercator(lon, lat) for lon, lat in zip(df[LON], df[LAT], strict=True)]
x_all, y_all = [p[0] for p in xy], [p[1] for p in xy]

# View fitted to the data bounds, widened on x to the aspect of the plot area so the tiles are not stretched
y_mid, y_span = (min(y_all) + max(y_all)) / 2, 1.18 * (max(y_all) - min(y_all))
x_mid, x_span = (min(x_all) + max(x_all)) / 2, max(1.12 * (max(x_all) - min(x_all)), y_span * PLOT_ASPECT)
view_x = (x_mid - x_span / 2, x_mid + x_span / 2)
view_y = (y_mid - y_span / 2, y_mid + y_span / 2)
# The range pygal actually draws: the view widened by 2% on every side
draw_x = (view_x[0] - PYGAL_PAD * x_span, view_x[1] + PYGAL_PAD * x_span)
draw_y = (view_y[0] - PYGAL_PAD * y_span, view_y[1] + PYGAL_PAD * y_span)

# Tiles covering the drawn range, joined into one image and cropped to it
world = 2 * math.pi * EARTH_R
tiles_per_side = 2**TILE_ZOOM
col_lo, col_hi = [(x + world / 2) / world * tiles_per_side for x in draw_x]
row_lo, row_hi = [(world / 2 - y) / world * tiles_per_side for y in (draw_y[1], draw_y[0])]
first_col, last_col = math.floor(col_lo), math.floor(col_hi)
first_row, last_row = math.floor(row_lo), math.floor(row_hi)
mosaic = Image.new("RGB", ((last_col - first_col + 1) * TILE_SIZE, (last_row - first_row + 1) * TILE_SIZE))
for col in range(first_col, last_col + 1):
    for row in range(first_row, last_row + 1):
        response = requests.get(TILE_URL.format(z=TILE_ZOOM, y=row, x=col), timeout=60)
        response.raise_for_status()
        tile = Image.open(io.BytesIO(response.content)).convert("RGB")
        mosaic.paste(tile, ((col - first_col) * TILE_SIZE, (row - first_row) * TILE_SIZE))
crop_box = tuple(
    v * TILE_SIZE for v in (col_lo - first_col, row_lo - first_row, col_hi - first_col, row_hi - first_row)
)
basemap = mosaic.crop(tuple(round(v) for v in crop_box))
jpeg = io.BytesIO()
basemap.save(jpeg, format="JPEG", quality=88)
basemap_href = "data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode()

title = "map-tile-background · python · pygal · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_font_size = max(44, round(66 * ratio))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(BAND_COLORS),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)

chart = _pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=LON,
    y_title=LAT,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=36,
    show_x_guides=True,
    show_y_guides=True,
    dots_size=18,
    stroke=False,
    margin=60,
    margin_top=110,
    margin_bottom=150,
    margin_left=200,
    margin_right=80,
    range=view_y,
    xrange=view_x,
    print_values=False,
    truncate_legend=-1,
    truncate_label=-1,
    explicit_size=True,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.series circle.dot {{ stroke: {PAGE_BG}; stroke-width: 4px; }}",
    ],
)

# Group stations into temperature bands (cool | mild | warm); the hover shows the station and its temperature only
band = pd.cut(df[TEMP], [-math.inf, *BAND_LIMITS, math.inf], right=False, labels=False)
for i, name in enumerate(BAND_NAMES):
    rows = df[band == i]
    points = [
        {"value": (x_all[j], y_all[j]), "label": df[STATION][j], "formatter": lambda _, t=df[TEMP][j]: f"{t:.1f} °C"}
        for j in rows.index
    ]
    chart.add(name, points, dots_size=DOT_SIZES[i])

# Degree labels at their true Mercator positions: every 10° of longitude and 5° of latitude inside the drawn range
lon_lo, lat_lo = from_mercator(draw_x[0], draw_y[0])
lon_hi, lat_hi = from_mercator(draw_x[1], draw_y[1])
chart.x_labels = [
    {"label": f"{lon}°", "value": to_mercator(lon, 0)[0]}
    for lon in range(10 * math.ceil(lon_lo / 10), int(lon_hi) + 1, 10)
]
chart.y_labels = [
    {"label": f"{lat}°", "value": to_mercator(0, lat)[1]}
    for lat in range(5 * math.ceil(lat_lo / 5), int(lat_hi) + 1, 5)
]

# Put the tile image behind the points: the first rect of the plot group is the plot background
svg = chart.render().decode()
plot_group = re.search(
    r'<g transform="translate\([^)]*\)" class="plot"><rect [^>]*width="([\d.]+)" height="([\d.]+)"[^>]*/>', svg
)
plot_w, plot_h = float(plot_group.group(1)), float(plot_group.group(2))
credit_size = 38
credit = (
    f'<rect x="{plot_w - 40 - 17.5 * credit_size:.0f}" y="{plot_h - credit_size - 36:.0f}" width="{17.5 * credit_size + 24:.0f}" '
    f'height="{credit_size + 20}" fill="{PAGE_BG}" fill-opacity="0.85" />'
    f'<text x="{plot_w - 28:.0f}" y="{plot_h - 30:.0f}" text-anchor="end" font-size="{credit_size}" fill="{INK}">{CREDIT}</text>'
)
image = (
    f'<image x="0" y="0" width="{plot_w}" height="{plot_h}" preserveAspectRatio="none" opacity="{TILE_ALPHA}" '
    f'href="{basemap_href}" />'
)
svg = svg[: plot_group.end()] + image + credit + svg[plot_group.end() :]

# Save PNG and interactive HTML
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800)

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
