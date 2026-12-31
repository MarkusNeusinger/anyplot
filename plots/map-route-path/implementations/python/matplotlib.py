"""anyplot.ai
map-route-path: Route Path Map
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import io
import math
import os
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: start and end markers take positions 1 and 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (a line on the page), stops of the render's theme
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
TILE_ZOOM = 14
TILE_ALPHA = (
    0.55 if THEME == "light" else 0.12
)  # translucent over the page color; the dark ground stays close to the dark page
# Axes box in figure fractions [left, bottom, width, height]: the map fills the square canvas
AXES_BOX = (0.12, 0.08, 0.72, 0.83)

# Columns: set these to your table's column names
LON = "Longitude (°)"  # role: lon
LAT = "Latitude (°)"  # role: lat
SEQUENCE = "Trail progress (waypoint)"  # role: sequence

# Data: replace this block with your own table, for example df = pd.read_csv("track.csv")
# Simulated hiking trail GPS track (Twin Peaks to Fillmore, San Francisco, kept on land)
np.random.seed(42)
n_points = 150
t = np.linspace(0, 4 * np.pi, n_points)
df = pd.DataFrame(
    {
        LON: -122.445 + 0.03 * t / (4 * np.pi) + 0.008 * np.sin(2 * t) + np.cumsum(np.random.randn(n_points) * 0.0003),
        LAT: 37.75 + 0.025 * np.sin(t) + 0.015 * np.cos(1.5 * t) + np.cumsum(np.random.randn(n_points) * 0.0003),
        SEQUENCE: np.arange(n_points),
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(SEQUENCE)
lon = df[LON].to_numpy()
lat = df[LAT].to_numpy()
sequence = df[SEQUENCE].to_numpy()

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes(AXES_BOX, facecolor=PAGE_BG)

# View fitted to the route, shaped like the axes box so that equal ground scale needs no letterboxing
cos_lat = math.cos(math.radians(lat.mean()))
box_ratio = AXES_BOX[2] / AXES_BOX[3]
ground_height = (lat.max() - lat.min()) * 1.12  # in degrees of latitude
ground_width = max(ground_height * box_ratio, (lon.max() - lon.min()) * cos_lat * 1.2)
x_mid, y_mid = (lon.min() + lon.max()) / 2, (lat.min() + lat.max()) / 2
x0, x1 = x_mid - ground_width / cos_lat / 2, x_mid + ground_width / cos_lat / 2
y0, y1 = y_mid - ground_width / box_ratio / 2, y_mid + ground_width / box_ratio / 2

# Fetch and stitch the tiles that cover the view
n_tiles = 2**TILE_ZOOM
tx_min = int((x0 + 180) / 360 * n_tiles)
tx_max = int((x1 + 180) / 360 * n_tiles)
ty_min = int((1 - math.asinh(math.tan(math.radians(y1))) / math.pi) / 2 * n_tiles)
ty_max = int((1 - math.asinh(math.tan(math.radians(y0))) / math.pi) / 2 * n_tiles)
stitched = Image.new("RGB", ((tx_max - tx_min + 1) * 256, (ty_max - ty_min + 1) * 256))
for tx in range(tx_min, tx_max + 1):
    for ty in range(ty_min, ty_max + 1):
        request = urllib.request.Request(
            TILE_URL.format(z=TILE_ZOOM, x=tx, y=ty), headers={"User-Agent": "anyplot.ai/1.0 (https://anyplot.ai)"}
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            stitched.paste(
                Image.open(io.BytesIO(response.read())).convert("RGB"), ((tx - tx_min) * 256, (ty - ty_min) * 256)
            )

# Geographic extent of the stitched image [left, right, bottom, top]
tile_extent = [
    tx_min / n_tiles * 360 - 180,
    (tx_max + 1) / n_tiles * 360 - 180,
    math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty_max + 1) / n_tiles)))),
    math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty_min / n_tiles)))),
]
ax.imshow(np.array(stitched), extent=tile_extent, alpha=TILE_ALPHA, zorder=0)

# Line segments colored along the route by sequence, on a page-colored casing so the line stays unbroken
points = np.array([lon, lat]).T.reshape(-1, 1, 2)
segments = np.concatenate([points[:-1], points[1:]], axis=1)
norm = plt.Normalize(sequence.min(), sequence.max())
casing = LineCollection(segments, colors=PAGE_BG, linewidth=5.5, capstyle="round", joinstyle="round", zorder=2)
ax.add_collection(casing)
lc = LineCollection(segments, cmap=imprint_seq, norm=norm, linewidth=3, capstyle="round", joinstyle="round", zorder=3)
lc.set_array(sequence[:-1])
line = ax.add_collection(lc)

ax.set_xlim(x0, x1)
ax.set_ylim(y0, y1)
# Equal ground scale: one degree of longitude is cos(latitude) as long as one of latitude
ax.set_aspect(1 / cos_lat)
ax.apply_aspect()
box = ax.get_position()
cax = fig.add_axes((box.x1 + 0.03, box.y0 + 0.2 * box.height, 0.03, 0.6 * box.height))
cbar = fig.colorbar(line, cax=cax)
cbar.set_label(SEQUENCE, fontsize=10, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, labelcolor=INK_SOFT, color=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Start and end markers: different shape and color
ax.scatter(
    lon[0], lat[0], s=150, c=IMPRINT_PALETTE[0], marker="o", edgecolors=PAGE_BG, linewidths=1.5, zorder=5, label="Start"
)
ax.scatter(
    lon[-1], lat[-1], s=150, c=IMPRINT_PALETTE[1], marker="s", edgecolors=PAGE_BG, linewidths=1.5, zorder=5, label="End"
)

# Direction arrows at intervals along the path
arrow_indices = np.linspace(len(df) // 8, len(df) - 1 - len(df) // 8, 5, dtype=int)
for i in arrow_indices:
    dx = lon[i + 1] - lon[i - 1]
    dy = lat[i + 1] - lat[i - 1]
    ax.annotate(
        "",
        xy=(lon[i] + dx * 0.3, lat[i] + dy * 0.3),
        xytext=(lon[i], lat[i]),
        arrowprops={"arrowstyle": "->", "color": INK, "lw": 2.0},
    )

# Style
ax.set_xlabel(LON, fontsize=10, color=INK)
ax.set_ylabel(LAT, fontsize=10, color=INK)
fig.suptitle("map-route-path · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.975)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Suppress offset notation so full coordinate values are shown
ax.ticklabel_format(useOffset=False, style="plain")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)


leg = ax.legend(fontsize=8, loc="upper left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)


ax.xaxis.set_major_locator(plt.MaxNLocator(3))

# Tile credit, required by the source
ax.text(
    0.99,
    0.012,
    TILE_CREDIT,
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=7,
    color=INK,
    bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.85},
    zorder=9,
)

# Save — no bbox_inches so figsize×dpi gives exact 2400×2400
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
