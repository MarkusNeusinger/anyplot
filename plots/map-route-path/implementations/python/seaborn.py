""" anyplot.ai
map-route-path: Route Path Map
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-31
"""

import io
import math
import os
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
# Imprint sequential ramp for marks (stops per theme)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
N_ARROWS = 4  # direction arrows spread evenly along the route
# USGS The National Map, topographic tiles: public, keyless, same in both themes (row before column in the URL)
TILE_URL = "https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}"
TILE_CREDIT = "Basemap: USGS The National Map"
TILE_ZOOM = 13
TILE_ALPHA = 0.55  # translucent over the page color, so the map stays quieter than the route

# Columns: set these to your table's column names
LON = "Longitude (°)"  # role: lon
LAT = "Latitude (°)"  # role: lat
TIME = "Elapsed Time (min)"  # role: timestamp

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# Mountain bike trail GPS track near Crested Butte, Colorado
np.random.seed(42)
n_points = 250

lat_steps = np.random.normal(0.0003, 0.0002, n_points)
lon_steps = np.random.normal(0.0004, 0.0003, n_points)
lat_steps[:80] += 0.00025
lon_steps[:80] += 0.00015
lat_steps[80:160] += 0.00010
lon_steps[80:160] -= 0.00020
lat_steps[160:] -= 0.00030
lon_steps[160:] += 0.00010

df = pd.DataFrame(
    {LON: -106.985 + np.cumsum(lon_steps), LAT: 38.870 + np.cumsum(lat_steps), TIME: np.linspace(0, 150, n_points)}
)

# Plot: reads only df and the constants above
fig, ax_map = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.11, right=0.90, top=0.92, bottom=0.12)

# Basemap: tiles covering the route plus room for the wide canvas, stitched into one image
lon_mid, lat_mid = (df[LON].min() + df[LON].max()) / 2, (df[LAT].min() + df[LAT].max()) / 2
tile_half_lon = np.ptp(df[LON]) * 1.2
tile_half_lat = np.ptp(df[LAT]) * 0.8
n_tiles = 2**TILE_ZOOM


def tile_x(lon):
    return int((lon + 180) / 360 * n_tiles)


def tile_y(lat):
    return int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n_tiles)


tx_min, tx_max = tile_x(lon_mid - tile_half_lon), tile_x(lon_mid + tile_half_lon)
ty_min, ty_max = tile_y(lat_mid + tile_half_lat), tile_y(lat_mid - tile_half_lat)
stitched = Image.new("RGB", ((tx_max - tx_min + 1) * 256, (ty_max - ty_min + 1) * 256))
headers = {"User-Agent": "anyplot.ai/1.0 (https://anyplot.ai; visualization demo)"}
for tx in range(tx_min, tx_max + 1):
    for ty in range(ty_min, ty_max + 1):
        request = urllib.request.Request(TILE_URL.format(z=TILE_ZOOM, x=tx, y=ty), headers=headers)
        with urllib.request.urlopen(request, timeout=20) as response:
            tile = Image.open(io.BytesIO(response.read())).convert("RGB")
        stitched.paste(tile, ((tx - tx_min) * 256, (ty - ty_min) * 256))
west, east = tx_min / n_tiles * 360 - 180, (tx_max + 1) / n_tiles * 360 - 180
north = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty_min / n_tiles))))
south = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty_max + 1) / n_tiles))))
ax_map.imshow(np.array(stitched), extent=[west, east, south, north], alpha=TILE_ALPHA, zorder=0)

# Connecting path in sequence order
sns.lineplot(data=df, x=LON, y=LAT, color=INK_SOFT, linewidth=2.8, alpha=0.75, ax=ax_map, sort=False, zorder=1)

# Waypoints colored by elapsed time
sc = ax_map.scatter(df[LON], df[LAT], c=df[TIME], cmap=imprint_seq, s=20, alpha=0.9, zorder=2, edgecolors="none")

# Start: brand green circle, ringed in ink so it stands out from the green end of the ramp
ax_map.scatter(
    df[LON].iloc[0], df[LAT].iloc[0], c=BRAND, s=300, marker="o", edgecolors=INK, linewidths=2, zorder=5, label="Start"
)

# End: purple square
ax_map.scatter(
    df[LON].iloc[-1],
    df[LAT].iloc[-1],
    c=IMPRINT_PALETTE[1],
    s=400,
    marker="s",
    edgecolors=INK,
    linewidths=2,
    zorder=5,
    label="End",
)

# Direction arrows along the path
for idx in np.linspace(len(df) * 0.2, len(df) * 0.8, N_ARROWS).astype(int):
    ax_map.annotate(
        "",
        xy=(df[LON].iloc[idx + 1], df[LAT].iloc[idx + 1]),
        xytext=(df[LON].iloc[idx], df[LAT].iloc[idx]),
        arrowprops={"arrowstyle": "->", "color": INK, "lw": 1.5},
        zorder=3,
    )

cbar = plt.colorbar(sc, ax=ax_map, pad=0.02, fraction=0.035)
cbar.set_label(TIME, fontsize=9, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Style
title = "Colorado Mountain Bike Trail  ·  map-route-path · python · seaborn · anyplot.ai"
ax_map.set_title(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK)
ax_map.set_xlabel(LON, fontsize=10, color=INK)
ax_map.set_ylabel(LAT, fontsize=10, color=INK)
ax_map.tick_params(axis="both", labelsize=8)
ax_map.grid(True, alpha=0.10, linewidth=0.8)
ax_map.legend(fontsize=8, loc="lower left", framealpha=0.9, markerscale=0.5, labelspacing=1.0, borderpad=0.8)
# View fitted to the route, at true ground proportions; the box fills sideways inside the tiles
pad_lon, pad_lat = np.ptp(df[LON]) * 0.06, np.ptp(df[LAT]) * 0.12
ax_map.set_xlim(df[LON].min() - pad_lon, df[LON].max() + pad_lon)
ax_map.set_ylim(df[LAT].min() - pad_lat, df[LAT].max() + pad_lat)
ax_map.set_aspect(1 / math.cos(math.radians(lat_mid)), adjustable="datalim")
ax_map.text(
    0.99,
    0.015,
    TILE_CREDIT,
    transform=ax_map.transAxes,
    fontsize=6,
    ha="right",
    va="bottom",
    color=INK_SOFT,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.92},
    zorder=10,
)
sns.despine(ax=ax_map)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
