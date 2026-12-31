"""anyplot.ai
map-tile-background: Map with Tile Background
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import io
import math
import os
import urllib.request

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_imshow,
    geom_label,
    geom_livemap,
    geom_point,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_size,
    theme,
    theme_void,
)
from lets_plot.export import ggsave
from lets_plot.settings_utils import maptiles_zxy
from PIL import Image


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the first (and only) series

# Column constants
STATION = "station"  # role: label
LAT = "lat"  # role: latitude
LON = "lon"  # role: longitude
TRIPS = "trips"  # role: size (average trips per day)
TRIPS_LABEL = "Average daily trips"

# Data: bike-share stations around Lower and Midtown Manhattan, with Brooklyn, Queens and Jersey City
df = pd.DataFrame(
    [
        ("Penn Station", 40.7506, -73.9935, 1850),
        ("Grand Central", 40.7527, -73.9772, 1620),
        ("Union Square", 40.7359, -73.9911, 1580),
        ("Times Square", 40.7580, -73.9855, 1400),
        ("Chelsea Market", 40.7424, -74.0061, 1310),
        ("Washington Square", 40.7308, -73.9973, 1250),
        ("Columbus Circle", 40.7681, -73.9819, 1210),
        ("Hudson Yards", 40.7536, -74.0010, 1180),
        ("Williamsburg", 40.7143, -73.9610, 1130),
        ("Hell's Kitchen", 40.7640, -73.9920, 1090),
        ("East Village", 40.7265, -73.9815, 1020),
        ("Wall Street", 40.7074, -74.0113, 980),
        ("SoHo", 40.7233, -74.0030, 940),
        ("DUMBO", 40.7010, -73.9880, 910),
        ("Central Park South", 40.7678, -73.9718, 900),
        ("Lower East Side", 40.7180, -73.9880, 860),
        ("Lincoln Center", 40.7725, -73.9835, 820),
        ("Tribeca", 40.7195, -74.0089, 780),
        ("Battery Park", 40.7033, -74.0130, 760),
        ("Murray Hill", 40.7490, -73.9790, 700),
        ("Greenpoint", 40.7297, -73.9540, 640),
        ("Upper East Side", 40.7736, -73.9566, 600),
        ("Long Island City", 40.7447, -73.9485, 560),
        ("Upper West Side", 40.7870, -73.9720, 540),
        ("Grove Street, Jersey City", 40.7195, -74.0430, 520),
        ("Hoboken Terminal", 40.7359, -74.0330, 480),
    ],
    columns=[STATION, LAT, LON, TRIPS],
)

# Plot
TITLE = "map-tile-background · python · letsplot · anyplot.ai"
CREDIT = "Basemap: USGS The National Map"
CAPTION = "Illustrative trip numbers, not published statistics."
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_ALPHA = 0.55  # the tiles are drawn translucent over the page color, quieter than the data
ZOOM = 14
TRIP_BREAKS = [600, 1200, 1800]

lon_min, lon_max = df[LON].min() - 0.012, df[LON].max() + 0.012
lat_min, lat_max = df[LAT].min() - 0.010, df[LAT].max() + 0.010


def tile_xy(lon, lat, zoom):
    """Fractional tile column and row of a coordinate (Web Mercator)."""
    n = 2**zoom
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def merc(lon, lat):
    """Web Mercator meters, the coordinates the tile image and the stations share."""
    r = 6378137.0
    return r * np.radians(lon), r * np.arcsinh(np.tan(np.radians(lat)))


# Interactive HTML: geom_livemap loads the USGS tiles, fitted to the data bounds
usgs_tiles = maptiles_zxy(url=TILE_URL, attribution=CREDIT, min_zoom=1, max_zoom=16)

plot_interactive = (
    ggplot()
    + geom_livemap(location=[lon_min, lat_min, lon_max, lat_max], tiles=usgs_tiles)
    + geom_point(
        aes(x=LON, y=LAT, size=TRIPS),
        data=df,
        fill=BRAND,
        color=PAGE_BG,
        alpha=0.85,
        shape=21,
        stroke=2,
        tooltips=layer_tooltips().title(f"@{STATION}").line(f"{TRIPS_LABEL}|@{TRIPS}"),
    )
    + scale_size(range=[5, 18], name=TRIPS_LABEL, breaks=TRIP_BREAKS)
    + labs(title=TITLE, caption=f"{CREDIT} | {CAPTION}")
    + ggsize(800, 450)
    + theme(
        plot_title=element_text(size=16, color=INK),
        plot_caption=element_text(size=10, color=INK_MUTED),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_position="right",
    )
)

ggsave(plot_interactive, f"plot-{THEME}.html", path=".")

# Static PNG: the same tiles, fetched, stitched and drawn as an image layer in Web Mercator
x0, y0 = tile_xy(lon_min, lat_max, ZOOM)
x1, y1 = tile_xy(lon_max, lat_min, ZOOM)
col_lo, col_hi, row_lo, row_hi = int(x0), int(x1), int(y0), int(y1)
mosaic = Image.new("RGB", ((col_hi - col_lo + 1) * 256, (row_hi - row_lo + 1) * 256))
for col in range(col_lo, col_hi + 1):
    for row in range(row_lo, row_hi + 1):
        url = TILE_URL.format(z=ZOOM, y=row, x=col)
        request = urllib.request.Request(url, headers={"User-Agent": "anyplot-render"})
        with urllib.request.urlopen(request, timeout=30) as response:
            tile = Image.open(io.BytesIO(response.read())).convert("RGB")
        mosaic.paste(tile, ((col - col_lo) * 256, (row - row_lo) * 256))

# Translucent over the page color
page_rgb = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)
image = (np.asarray(mosaic, dtype=float) * TILE_ALPHA + page_rgb * (1 - TILE_ALPHA)).astype(np.uint8)

# Image extent in Web Mercator meters: outer edges of the mosaic's tiles
n_tiles = 2**ZOOM
world = 2 * math.pi * 6378137.0
left = (col_lo / n_tiles - 0.5) * world
right = ((col_hi + 1) / n_tiles - 0.5) * world
top = (0.5 - row_lo / n_tiles) * world
bottom = (0.5 - (row_hi + 1) / n_tiles) * world

df_map = df.assign(
    mx=merc(df[LON].to_numpy(), df[LAT].to_numpy())[0], my=merc(df[LON].to_numpy(), df[LAT].to_numpy())[1]
)
x_lo, y_hi = merc(lon_min, lat_max)
x_hi, y_lo = merc(lon_max, lat_min)

plot_static = (
    ggplot()
    + geom_imshow(image, extent=[left, right, bottom, top])
    + geom_point(
        aes(x="mx", y="my", size=TRIPS), data=df_map, fill=BRAND, color=PAGE_BG, alpha=0.85, shape=21, stroke=1.5
    )
    + geom_label(
        x=x_hi,
        y=y_lo,
        label=CREDIT,
        hjust=1,
        vjust=0,
        size=3.5,
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_padding=0.4,
        label_r=0,
        label_size=0,
    )
    + scale_size(range=[4, 13], name=TRIPS_LABEL, breaks=TRIP_BREAKS)
    + coord_fixed(xlim=[x_lo, x_hi], ylim=[y_lo, y_hi])
    + labs(title=TITLE, caption=CAPTION)
    + theme_void()
    + theme(
        plot_title=element_text(size=16, color=INK),
        plot_caption=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_position="bottom",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

# A fixed aspect leaves the canvas edges transparent: a one-panel grid paints the page color
plot_static = (
    gggrid([plot_static]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))
)

ggsave(plot_static, f"plot-{THEME}.png", path=".", scale=4)
