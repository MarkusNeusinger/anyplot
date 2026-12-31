"""anyplot.ai
map-tile-background: Map with Tile Background
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-27
"""

import io
import os
import urllib.request

import numpy as np
import pandas as pd
from PIL import Image
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_raster,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_identity,
    scale_size_continuous,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
ZOOM = 14
TILE_OPACITY = 0.55  # tiles over the page color, so the map stays quieter than the data
EARTH_RADIUS = 6378137.0  # Web Mercator (EPSG:3857) sphere, meters

# Columns
NAME = "name"  # role: label
LAT = "lat"  # role: y position
LON = "lon"  # role: x position
VISITORS = "visitors"  # role: marker size (thousands per year)
CATEGORY = "category"  # role: marker color

# Data: San Francisco landmarks with illustrative visitor counts (thousands per year)
df = pd.DataFrame(
    {
        NAME: [
            "Golden Gate Bridge",
            "Alcatraz Island",
            "Fisherman's Wharf",
            "Pier 39",
            "Cable Cars",
            "Chinatown",
            "Union Square",
            "Ferry Building",
            "Palace of Fine Arts",
            "Coit Tower",
            "Oracle Park",
            "Exploratorium",
            "de Young Museum",
            "California Academy",
            "Lombard Street",
        ],
        LAT: [
            37.8199,
            37.8267,
            37.8080,
            37.8087,
            37.7873,
            37.7941,
            37.7879,
            37.7955,
            37.8020,
            37.8024,
            37.7786,
            37.8016,
            37.7714,
            37.7699,
            37.8021,
        ],
        LON: [
            -122.4783,
            -122.4230,
            -122.4177,
            -122.4098,
            -122.4119,
            -122.4070,
            -122.4075,
            -122.3935,
            -122.4486,
            -122.4058,
            -122.3893,
            -122.3976,
            -122.4687,
            -122.4663,
            -122.4187,
        ],
        VISITORS: [10500, 1700, 12000, 10000, 7000, 2000, 15000, 6000, 2000, 500, 3500, 1000, 1200, 2500, 2000],
        CATEGORY: [
            "Landmark",
            "Historic",
            "Tourism",
            "Tourism",
            "Transport",
            "Cultural",
            "Shopping",
            "Tourism",
            "Landmark",
            "Landmark",
            "Sports",
            "Museum",
            "Museum",
            "Museum",
            "Landmark",
        ],
    }
)


# Web Mercator position of each landmark (axes show degrees, the map is drawn in meters)
def mercator_x(lon):
    return EARTH_RADIUS * np.radians(lon)


def mercator_y(lat):
    return EARTH_RADIUS * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


df["x"] = mercator_x(df[LON])
df["y"] = mercator_y(df[LAT])

# View fitted to the data bounds, padded so circles and labels stay inside
lon_span = df[LON].max() - df[LON].min()
lat_span = df[LAT].max() - df[LAT].min()
lon_lo, lon_hi = df[LON].min() - 0.25 * lon_span, df[LON].max() + 0.2 * lon_span
lat_lo, lat_hi = df[LAT].min() - 0.15 * lat_span, df[LAT].max() + 0.15 * lat_span
x_lo, x_hi = mercator_x(lon_lo), mercator_x(lon_hi)
y_lo, y_hi = mercator_y(lat_lo), mercator_y(lat_hi)

# Tile range covering the view
n_tiles = 2**ZOOM
world = np.pi * EARTH_RADIUS
col_lo = int(np.floor((x_lo / world + 1) / 2 * n_tiles))
col_hi = int(np.floor((x_hi / world + 1) / 2 * n_tiles))
row_lo = int(np.floor((1 - y_hi / world) / 2 * n_tiles))
row_hi = int(np.floor((1 - y_lo / world) / 2 * n_tiles))

mosaic = Image.new("RGB", ((col_hi - col_lo + 1) * 256, (row_hi - row_lo + 1) * 256))
for col in range(col_lo, col_hi + 1):
    for row in range(row_lo, row_hi + 1):
        request = urllib.request.Request(
            TILE_URL.format(z=ZOOM, y=row, x=col), headers={"User-Agent": "anyplot-plot-generator"}
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            tile = Image.open(io.BytesIO(response.read())).convert("RGB")
        mosaic.paste(tile, ((col - col_lo) * 256, (row - row_lo) * 256))

# Tiles blended over the page color: the same tiles in both themes, quieter than the data
page_rgb = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)
basemap = (TILE_OPACITY * np.asarray(mosaic, dtype=float) + (1 - TILE_OPACITY) * page_rgb).astype(np.uint8)

tile_x_lo = (col_lo / n_tiles * 2 - 1) * world
tile_x_hi = ((col_hi + 1) / n_tiles * 2 - 1) * world
tile_y_hi = (1 - row_lo / n_tiles * 2) * world
tile_y_lo = (1 - (row_hi + 1) / n_tiles * 2) * world

# One raster cell per tile pixel, filled with its own color
pixel_rows, pixel_cols = basemap.shape[:2]
col_grid, row_grid = np.meshgrid(np.arange(pixel_cols), np.arange(pixel_rows))
df_basemap = pd.DataFrame(
    {
        "x": tile_x_lo + (col_grid.ravel() + 0.5) * (tile_x_hi - tile_x_lo) / pixel_cols,
        "y": tile_y_hi - (row_grid.ravel() + 0.5) * (tile_y_hi - tile_y_lo) / pixel_rows,
        "color": ["#%02x%02x%02x" % tuple(rgb) for rgb in basemap.reshape(-1, 3)],
    }
)

# Names of the three most visited landmarks, each placed beside its own circle
label_side = {
    "Union Square": {"ha": "center", "dx": 0, "dy": -650},
    "Fisherman's Wharf": {"ha": "right", "dx": -520, "dy": 0},
    "Golden Gate Bridge": {"ha": "left", "dx": 520, "dy": 0},
}
top3 = df.nlargest(3, VISITORS).copy()
top3["label_x"] = [row["x"] + label_side[row[NAME]]["dx"] for _, row in top3.iterrows()]
top3["label_y"] = [row["y"] + label_side[row[NAME]]["dy"] for _, row in top3.iterrows()]
top3["label_ha"] = [label_side[n]["ha"] for n in top3[NAME]]

# Axis ticks in degrees, placed at their Web Mercator positions
lon_ticks = [-122.50, -122.45, -122.40]
lat_ticks = [37.76, 37.78, 37.80, 37.82]

title = "map-tile-background · python · plotnine · anyplot.ai"

# Plot
plot = (
    ggplot(df, aes(x="x", y="y"))
    + geom_raster(aes(x="x", y="y", fill="color"), data=df_basemap, interpolate=True)
    + scale_fill_identity()
    + geom_point(aes(color=CATEGORY, size=VISITORS), alpha=0.9, stroke=0.4)
    + scale_size_continuous(range=(2, 10), name="Visitors\n(K/yr)")
    + scale_color_manual(values=IMPRINT_PALETTE, limits=df[CATEGORY].unique().tolist(), name="Category")
    + guides(size=guide_legend(override_aes={"color": INK_SOFT}))
    + geom_label(
        aes(x="label_x", y="label_y", label=NAME, ha="label_ha"),
        data=top3,
        size=8,
        fill=ELEVATED_BG,
        color=INK,
        alpha=0.9,
        label_padding=0.15,
    )
    + annotate(
        "label",
        x=x_hi - 250,
        y=y_lo + 250,
        label="Basemap: USGS The National Map",
        size=8,
        ha="right",
        va="bottom",
        fill=ELEVATED_BG,
        color=INK_SOFT,
        alpha=0.9,
        label_padding=0.15,
    )
    + scale_x_continuous(
        breaks=[mercator_x(v) for v in lon_ticks], labels=[f"{v:.2f}" for v in lon_ticks], expand=(0, 0)
    )
    + scale_y_continuous(
        breaks=[mercator_y(v) for v in lat_ticks], labels=[f"{v:.2f}" for v in lat_ticks], expand=(0, 0)
    )
    + coord_fixed(xlim=(x_lo, x_hi), ylim=(y_lo, y_hi))
    + labs(
        title=title,
        x="Longitude (°)",
        y="Latitude (°)",
        caption="Illustrative visitor numbers, not published statistics.",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        plot_caption=element_text(size=8, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        legend_key_size=10,
        plot_margin=0.01,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
