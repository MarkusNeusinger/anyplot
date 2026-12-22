"""anyplot.ai
map-tile-background: Map with Tile Background
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-27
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

# Imprint palette (continuous ramp below uses the marks stops)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
ZOOM = 15  # USGS topo serves streets up to zoom 16
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
ATTRIBUTION = "Basemap: USGS The National Map"
TILE_ALPHA = 0.65  # tiles sit translucent over the page so the markers stay the loudest layer
# Label offset in points (dx, dy) and alignment for each side a label may sit on
LABEL_SIDES = {
    "right": (12, 0, "left", "center"),
    "left": (-12, 0, "right", "center"),
    "above": (0, 14, "center", "bottom"),
    "below": (0, -14, "center", "top"),
}

# Columns: set these to your table's column names
NAME = "Attraction"  # role: label
LAT = "Latitude"  # role: lat
LON = "Longitude"  # role: lon
VISITORS = "Daily visitors"  # role: value
LABEL_SIDE = "Label side"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("places.csv")
df = pd.DataFrame(
    {
        NAME: [
            "Lincoln Memorial",
            "Vietnam Veterans Memorial",
            "WWII Memorial",
            "Washington Monument",
            "Jefferson Memorial",
            "MLK Memorial",
            "White House",
            "Natural History Museum",
            "Air and Space Museum",
            "National Archives",
            "U.S. Capitol",
        ],
        LAT: [38.8893, 38.8914, 38.8894, 38.8895, 38.8814, 38.8861, 38.8977, 38.8913, 38.8882, 38.8928, 38.8899],
        LON: [
            -77.0502,
            -77.0477,
            -77.0405,
            -77.0353,
            -77.0365,
            -77.0446,
            -77.0365,
            -77.0261,
            -77.0199,
            -77.0230,
            -77.0091,
        ],
        VISITORS: [22000, 14500, 12000, 17500, 11000, 8500, 16000, 19500, 21500, 7500, 13500],
        LABEL_SIDE: ["below", "above", "below", "right", "right", "below", "right", "left", "below", "right", "above"],
    }
)

# Plot: reads only df and the constants above
lats, lons, visitors = df[LAT].to_numpy(), df[LON].to_numpy(), df[VISITORS].to_numpy()
lat_pad = (lats.max() - lats.min()) * 0.12
lon_pad = (lons.max() - lons.min()) * 0.1
lat_min, lat_max = lats.min() - lat_pad, lats.max() + lat_pad
lon_min, lon_max = lons.min() - lon_pad, lons.max() + lon_pad

# Tile index range for the bounding box (Web Mercator, row before column in the URL)
n_tiles = 2**ZOOM
tx_min = int((lon_min + 180) / 360 * n_tiles)
tx_max = int((lon_max + 180) / 360 * n_tiles)
ty_min = int((1 - math.asinh(math.tan(math.radians(lat_max))) / math.pi) / 2 * n_tiles)
ty_max = int((1 - math.asinh(math.tan(math.radians(lat_min))) / math.pi) / 2 * n_tiles)

# Fetch and stitch the tiles into one image
tile_size = 256
stitched = Image.new("RGB", ((tx_max - tx_min + 1) * tile_size, (ty_max - ty_min + 1) * tile_size))
headers = {"User-Agent": "anyplot.ai/1.0 (https://anyplot.ai; visualization demo)"}
for tx in range(tx_min, tx_max + 1):
    for ty in range(ty_min, ty_max + 1):
        req = urllib.request.Request(TILE_URL.format(z=ZOOM, x=tx, y=ty), headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            tile = Image.open(io.BytesIO(resp.read())).convert("RGB")
        stitched.paste(tile, ((tx - tx_min) * tile_size, (ty - ty_min) * tile_size))

# Geographic extent of the stitched image [left, right, bottom, top]
nw_lon = tx_min / n_tiles * 360 - 180
nw_lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty_min / n_tiles))))
se_lon = (tx_max + 1) / n_tiles * 360 - 180
se_lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty_max + 1) / n_tiles))))

title = "National Mall Attractions · map-tile-background · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title)))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.imshow(np.array(stitched), extent=[nw_lon, se_lon, se_lat, nw_lat], alpha=TILE_ALPHA, zorder=0)

# Size and color both encode daily visitors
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

# Name labels on plates with thin leader lines
for name, lon, lat, side in zip(df[NAME], lons, lats, df[LABEL_SIDE], strict=True):
    dx, dy, ha, va = LABEL_SIDES[side]
    ax.annotate(
        name,
        (lon, lat),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=7,
        ha=ha,
        va=va,
        color=INK,
        bbox={"boxstyle": "round,pad=0.15", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.88},
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.6, "shrinkA": 0, "shrinkB": 4},
        zorder=8,
    )

cbar = plt.colorbar(scatter, ax=ax, shrink=0.75, pad=0.02)
cbar.set_label(VISITORS, fontsize=8, color=INK_SOFT)
cbar.ax.tick_params(labelsize=7, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Fit the view to the data; equal ground scale (one degree of longitude is cos(latitude) of one of latitude)
ax.set_xlim(lon_min, lon_max)
ax.set_ylim(lat_min, lat_max)
ax.set_aspect(1 / math.cos(math.radians(lats.mean())))
ax.set_xlabel(LON, fontsize=10, color=INK)
ax.set_ylabel(LAT, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f"{x:.3f}°"))
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, p: f"{y:.3f}°"))
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Tile credit in the lower-right corner
ax.text(
    0.99,
    0.01,
    ATTRIBUTION,
    transform=ax.transAxes,
    fontsize=6,
    ha="right",
    va="bottom",
    color=INK_MUTED,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
    zorder=10,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
