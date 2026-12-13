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
    element_blank,
    element_line,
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EARTH_RADIUS = 6378137.0  # Web Mercator sphere radius in metres, the projection of every slippy-map tile
ATTRIBUTION = "© OpenStreetMap contributors"
PANEL_ASPECT = 1.75  # width / height of the map panel on the 8 x 4.5 in canvas
RASTER_COLS = 1400  # tile pixels kept across the map width
VIEW_PAD = 0.14  # share of the data extent kept free around the points

# Columns: set these to your table's column names
NAME = "Landmark"  # role: label
LAT = "Latitude (°)"  # role: lat
LON = "Longitude (°)"  # role: lon
VISITORS = "Visitors (K/yr)"  # role: value
CATEGORY = "Category"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("places.csv")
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

# Plot: reads only df and the constants above
# Project the points to Web Mercator metres, the coordinates the tiles are laid out in
df["x"] = EARTH_RADIUS * np.radians(df[LON])
df["y"] = EARTH_RADIUS * np.log(np.tan(np.pi / 4 + np.radians(df[LAT]) / 2))

# View fitted to the data bounds, widened to the panel's aspect ratio
cx, cy = (df["x"].min() + df["x"].max()) / 2, (df["y"].min() + df["y"].max()) / 2
half_w = max(
    (df["x"].max() - df["x"].min()) * (1 + VIEW_PAD) / 2,
    (df["y"].max() - df["y"].min()) * (1 + VIEW_PAD) / 2 * PANEL_ASPECT,
)
half_h = half_w / PANEL_ASPECT
xlim, ylim = (cx - half_w, cx + half_w), (cy - half_h, cy + half_h)

# Zoom level whose tiles are about a fifth of the view width
zoom = int(round(np.log2(2 * np.pi * EARTH_RADIUS * 5 / (2 * half_w))))
n_tiles = 2**zoom
tile_m = 2 * np.pi * EARTH_RADIUS / n_tiles
origin = np.pi * EARTH_RADIUS
col_min, col_max = int((xlim[0] + origin) // tile_m), int((xlim[1] + origin) // tile_m)
row_min, row_max = int((origin - ylim[1]) // tile_m), int((origin - ylim[0]) // tile_m)

# Fetch the tiles (256 px images) and stitch them into one mosaic
tile_px = 256
mosaic = Image.new("RGB", ((col_max - col_min + 1) * tile_px, (row_max - row_min + 1) * tile_px))
for col in range(col_min, col_max + 1):
    for row in range(row_min, row_max + 1):
        url = f"https://tile.openstreetmap.org/{zoom}/{col}/{row}.png"
        request = urllib.request.Request(url, headers={"User-Agent": "anyplot-catalogue/1.0 (plot example)"})
        with urllib.request.urlopen(request, timeout=30) as response:
            tile = Image.open(io.BytesIO(response.read())).convert("RGB")
        mosaic.paste(tile.resize((tile_px, tile_px)), ((col - col_min) * tile_px, (row - row_min) * tile_px))

# Crop the mosaic to the view and turn its pixels into raster cells (plotnine draws images as geom_raster)
px_per_m = tile_px / tile_m
left, top_px = (xlim[0] - (col_min * tile_m - origin)) * px_per_m, ((origin - row_min * tile_m) - ylim[1]) * px_per_m
view = mosaic.crop(
    (round(left), round(top_px), round(left + 2 * half_w * px_per_m), round(top_px + 2 * half_h * px_per_m))
)
view = view.resize((RASTER_COLS, round(RASTER_COLS / PANEL_ASPECT)), Image.LANCZOS)
rgb = np.asarray(view)
n_rows, n_cols = rgb.shape[:2]
cell_x = xlim[0] + (np.arange(n_cols) + 0.5) * (xlim[1] - xlim[0]) / n_cols
cell_y = ylim[1] - (np.arange(n_rows) + 0.5) * (ylim[1] - ylim[0]) / n_rows
df_tiles = pd.DataFrame(
    {
        "x": np.tile(cell_x, n_rows),
        "y": np.repeat(cell_y, n_cols),
        "color": [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in rgb.reshape(-1, 3)],
    }
)

# Axis ticks in degrees, placed where the projected grid lines fall
lon_step, lat_step = 0.02, 0.02
lon_ticks = np.arange(
    np.ceil(np.degrees(xlim[0] / EARTH_RADIUS) / lon_step) * lon_step, np.degrees(xlim[1] / EARTH_RADIUS), lon_step
)
lat_lo = np.degrees(2 * np.arctan(np.exp(ylim[0] / EARTH_RADIUS)) - np.pi / 2)
lat_hi = np.degrees(2 * np.arctan(np.exp(ylim[1] / EARTH_RADIUS)) - np.pi / 2)
lat_ticks = np.arange(np.ceil(lat_lo / lat_step) * lat_step, lat_hi, lat_step)
x_breaks = EARTH_RADIUS * np.radians(lon_ticks)
y_breaks = EARTH_RADIUS * np.log(np.tan(np.pi / 4 + np.radians(lat_ticks) / 2))

# Names for the three most visited places, each label beside its own marker
top = df.nlargest(3, VISITORS)
label_offset = half_w * 0.02

title = "map-tile-background · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_raster(aes(x="x", y="y", fill="color"), data=df_tiles, interpolate=True)
    + scale_fill_identity()
    + geom_point(aes(x="x", y="y", color=CATEGORY, size=VISITORS), data=df, alpha=0.95)
    + geom_label(
        aes(x="x", y="y", label=NAME),
        data=top,
        size=5.5,
        ha="left",
        nudge_x=label_offset * 1.6,
        nudge_y=label_offset * 0.8,
        fill=ELEVATED_BG,
        color=INK,
        label_padding=0.15,
        label_size=0,
    )
    + annotate(
        "label",
        x=xlim[1] - half_w * 0.012,
        y=ylim[0] + half_h * 0.03,
        label=ATTRIBUTION,
        size=5.5,
        ha="right",
        va="bottom",
        fill=ELEVATED_BG,
        color=INK_SOFT,
        label_size=0,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=df[CATEGORY].unique().tolist())
    + scale_size_continuous(range=(3, 11))
    + guides(size=guide_legend(override_aes={"color": INK_SOFT}))
    + scale_x_continuous(breaks=x_breaks, labels=[f"{v:.2f}" for v in lon_ticks], expand=(0, 0))
    + scale_y_continuous(breaks=y_breaks, labels=[f"{v:.2f}" for v in lat_ticks], expand=(0, 0))
    + coord_fixed(ratio=1, xlim=xlim, ylim=ylim)
    + labs(title=title, x=LON, y=LAT, color=CATEGORY, size=VISITORS)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_position="right",
        plot_margin=0.01,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
