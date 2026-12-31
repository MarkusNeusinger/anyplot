""" anyplot.ai
map-tile-background: Map with Tile Background
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-31
"""

import io
import math
import os
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first position is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Continuous colormap (Imprint marks stops) for visitor density
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
# USGS The National Map, topographic tiles: public, keyless, same in both themes (row before column in the URL)
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_CREDIT = "Basemap: USGS The National Map"
TILE_ZOOM = 16  # finest level the source serves
TILE_ALPHA = 0.55  # translucent over the page color, so the map stays quieter than the data
CAPTION = "Illustrative visitor numbers, not published statistics."
# Axes box in figure fractions [left, bottom, width, height]: the map takes 77 % of the picture height
AXES_BOX = (0.11, 0.13, 0.76, 0.77)

# Columns: set these to your table's column names
SIGHT = "Sight"  # role: label
LAT = "Latitude (°)"  # role: lat
LON = "Longitude (°)"  # role: lon
VISITORS = "Daily visitors"  # role: value
PLATE_DX = "Plate offset x (pt)"  # role: extra
PLATE_DY = "Plate offset y (pt)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sights.csv")
df = pd.DataFrame(
    {
        SIGHT: [
            "Lincoln Memorial",
            "WWII Memorial",
            "Washington Monument",
            "White House",
            "Jefferson Memorial",
            "MLK Memorial",
            "Ford's Theatre",
            "Natural History Museum",
            "Air and Space Museum",
            "U.S. Capitol",
            "Library of Congress",
        ],
        LAT: [38.8893, 38.8894, 38.8895, 38.8977, 38.8814, 38.8861, 38.8967, 38.8913, 38.8882, 38.8899, 38.8887],
        LON: [
            -77.0502,
            -77.0405,
            -77.0353,
            -77.0365,
            -77.0365,
            -77.0448,
            -77.0258,
            -77.0261,
            -77.0199,
            -77.0091,
            -77.0047,
        ],
        VISITORS: [22000, 12500, 16500, 15000, 9500, 7500, 8200, 19500, 20500, 14000, 10500],
        PLATE_DX: [0, 0, 0, 22, 0, 0, 14, 0, 0, 0, 0],
        PLATE_DY: [26, 24, -28, 0, 24, -24, 0, 28, -28, -26, 24],
    }
)

# Plot
title = "Washington, D.C. Sights · map-tile-background · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title)))

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes(AXES_BOX, facecolor=PAGE_BG)

lats = df[LAT].to_numpy()
lons = df[LON].to_numpy()
visitors = df[VISITORS].to_numpy()

# View fitted to the data, shaped like the axes box so that equal ground scale needs no letterboxing
cos_lat = math.cos(math.radians(lats.mean()))
box_ratio = (AXES_BOX[2] * 8) / (AXES_BOX[3] * 4.5)
ground_width = max(np.ptp(lons) * cos_lat * 1.2, np.ptp(lats) * 1.45 * box_ratio)  # in degrees of latitude
lon_min = (lons.min() + lons.max()) / 2 - ground_width / cos_lat / 2
lon_max = (lons.min() + lons.max()) / 2 + ground_width / cos_lat / 2
lat_min = (lats.min() + lats.max()) / 2 - ground_width / box_ratio / 2
lat_max = (lats.min() + lats.max()) / 2 + ground_width / box_ratio / 2

# Tile index range for the view
n_tiles = 2**TILE_ZOOM
tx_min = int((lon_min + 180) / 360 * n_tiles)
tx_max = int((lon_max + 180) / 360 * n_tiles)
ty_min = int((1 - math.asinh(math.tan(math.radians(lat_max))) / math.pi) / 2 * n_tiles)
ty_max = int((1 - math.asinh(math.tan(math.radians(lat_min))) / math.pi) / 2 * n_tiles)

# Fetch and stitch tiles into a single image
tile_size = 256
stitched = Image.new("RGB", ((tx_max - tx_min + 1) * tile_size, (ty_max - ty_min + 1) * tile_size))
ua = {"User-Agent": "anyplot.ai/1.0 (https://anyplot.ai; visualization demo)"}
for tx in range(tx_min, tx_max + 1):
    for ty in range(ty_min, ty_max + 1):
        req = urllib.request.Request(TILE_URL.format(z=TILE_ZOOM, x=tx, y=ty), headers=ua)
        with urllib.request.urlopen(req, timeout=20) as resp:
            tile = Image.open(io.BytesIO(resp.read())).convert("RGB")
        stitched.paste(tile, ((tx - tx_min) * tile_size, (ty - ty_min) * tile_size))

# Geographic extent of the stitched image [left, right, bottom, top]
nw_lon = tx_min / n_tiles * 360 - 180
nw_lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty_min / n_tiles))))
se_lon = (tx_max + 1) / n_tiles * 360 - 180
se_lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty_max + 1) / n_tiles))))

ax.imshow(np.array(stitched), extent=[nw_lon, se_lon, se_lat, nw_lat], alpha=TILE_ALPHA, zorder=0)

# Scatter: size and color both encode daily visitor count
sizes = 60 + (visitors - visitors.min()) / (visitors.max() - visitors.min()) * 290

scatter = ax.scatter(
    lons,
    lats,
    c=visitors,
    s=sizes,
    cmap=imprint_seq,
    vmin=visitors.min(),
    vmax=visitors.max(),
    alpha=0.95,
    edgecolors=PAGE_BG,
    linewidth=1.5,
    zorder=5,
)

# Name plates at the offsets of the table, each on a side where its leader crosses no other marker
for i in range(len(df)):
    dx, dy = df[PLATE_DX].iloc[i], df[PLATE_DY].iloc[i]
    ax.annotate(
        df[SIGHT].iloc[i],
        (lons[i], lats[i]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=7,
        ha="left" if dx > 0 else "center",
        va="center" if dy == 0 else ("bottom" if dy > 0 else "top"),
        color=INK,
        bbox={"boxstyle": "round,pad=0.2", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.92},
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.7, "shrinkA": 0, "shrinkB": 5},
        zorder=8,
    )

# Colorbar
cax = fig.add_axes([0.895, AXES_BOX[1] + 0.12, 0.016, AXES_BOX[3] - 0.24])
cbar = fig.colorbar(scatter, cax=cax)
cbar.set_label(VISITORS, fontsize=8, color=INK_SOFT)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v:,.0f}"))
cbar.outline.set_edgecolor(INK_SOFT)

# Axis limits and labels
ax.set_xlim(lon_min, lon_max)
ax.set_ylim(lat_min, lat_max)
# Equal ground scale: one degree of longitude is cos(latitude) as long as one of latitude
ax.set_aspect(1 / cos_lat)
ax.set_xlabel(LON, fontsize=10, color=INK)
ax.set_ylabel(LAT, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f"{x:.3f}"))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, p: f"{y:.3f}"))

for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Tile credit (required by the source) and the note on the numbers, in the lower corners of the map
ax.text(
    0.99,
    0.015,
    TILE_CREDIT,
    transform=ax.transAxes,
    fontsize=6,
    ha="right",
    va="bottom",
    color=INK_SOFT,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.92},
    zorder=10,
)
ax.text(
    0.01,
    0.015,
    CAPTION,
    transform=ax.transAxes,
    fontsize=6,
    ha="left",
    va="bottom",
    color=INK_SOFT,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.92},
    zorder=10,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
