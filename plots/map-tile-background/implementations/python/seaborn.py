""" anyplot.ai
map-tile-background: Map with Tile Background
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
"""

import io
import os
import urllib.request

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from PIL import Image


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
MIDPOINT = "#6B6A63" if THEME == "light" else "#686762"  # marks midpoint of the Imprint diverging ramp

# Continuous data → Imprint diverging cmap, oriented cold-blue → neutral → hot-red
# so the temperature reads with the conventional hot→red / cold→blue mapping.
imprint_div = LinearSegmentedColormap.from_list("imprint_div", ["#4467A3", MIDPOINT, "#AE3030"])

# Data: a curated, well-spread set of Bay Area weather stations (avoids the dense
# southern cluster that caused label overlap in the previous attempt). Temperature
# encodes the Bay's coast-to-inland microclimate gradient.
np.random.seed(42)

stations_data = {
    "name": [
        "SF Downtown",
        "Oakland",
        "Berkeley",
        "Richmond",
        "Concord",
        "Walnut Creek",
        "Livermore",
        "Fremont",
        "Hayward",
        "Palo Alto",
        "San Jose",
        "Half Moon Bay",
    ],
    "lat": [37.7749, 37.8044, 37.8716, 37.9358, 37.9780, 37.9101, 37.6819, 37.5485, 37.6688, 37.4419, 37.3382, 37.4636],
    "lon": [
        -122.4194,
        -122.2712,
        -122.2727,
        -122.3477,
        -122.0311,
        -122.0652,
        -121.7680,
        -121.9886,
        -122.0808,
        -122.1430,
        -121.8863,
        -122.4286,
    ],
    "temperature": [17.8, 19.4, 18.1, 16.9, 24.6, 23.5, 26.2, 21.0, 19.8, 20.3, 22.7, 15.4],
    # Side of the marker the name plate stands on (+1 right, -1 left) and its
    # vertical shift in points, so it stays clear of every circle.
    "side": [-1, 1, -1, -1, 1, 1, 1, 1, -1, -1, 1, -1],
    "dy": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
}

df = pd.DataFrame(stations_data)

# --- Web Mercator tiling -----------------------------------------------------
ZOOM = 11  # city-level detail for a metro-area extent
TILE = 256
N = TILE * 2**ZOOM  # global pixel span at this zoom

# Web Mercator: project lon/lat → global-pixel coords. Inlined (vectorized numpy)
# to keep a flat, no-helper-functions structure; gx = (lon+180)/360·N,
# gy = (1 − asinh(tan(lat))/π)/2·N.
df["gx"] = (df["lon"] + 180.0) / 360.0 * N
df["gy"] = (1.0 - np.arcsinh(np.tan(np.radians(df["lat"]))) / np.pi) / 2.0 * N

# Padded data bounds in lon/lat, projected with the same formula, then expand to
# the 16:9 canvas aspect so the map fills the whole frame without distorting it.
pad_lon, pad_lat = 0.12, 0.14
wx0 = (df["lon"].min() - pad_lon + 180.0) / 360.0 * N
wx1 = (df["lon"].max() + pad_lon + 180.0) / 360.0 * N
wy_top = (1.0 - np.arcsinh(np.tan(np.radians(df["lat"].max() + pad_lat))) / np.pi) / 2.0 * N
wy_bot = (1.0 - np.arcsinh(np.tan(np.radians(df["lat"].min() - pad_lat))) / np.pi) / 2.0 * N
W, H = wx1 - wx0, wy_bot - wy_top
ASPECT = 16 / 9
if W / H < ASPECT:
    new_w = H * ASPECT
    cx = (wx0 + wx1) / 2
    wx0, wx1 = cx - new_w / 2, cx + new_w / 2
else:
    new_h = W / ASPECT
    cy = (wy_top + wy_bot) / 2
    wy_top, wy_bot = cy - new_h / 2, cy + new_h / 2

# Tiles covering the window
tx0, tx1 = int(wx0 // TILE), int((wx1 - 1) // TILE)
ty0, ty1 = int(wy_top // TILE), int((wy_bot - 1) // TILE)

stitched = Image.new("RGB", ((tx1 - tx0 + 1) * TILE, (ty1 - ty0 + 1) * TILE))
headers = {"User-Agent": "anyplot.ai/1.0 (educational visualization)"}
for tx in range(tx0, tx1 + 1):
    for ty in range(ty0, ty1 + 1):
        url = f"https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{ZOOM}/{ty}/{tx}"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                tile = Image.open(io.BytesIO(resp.read())).convert("RGB")
        except Exception:
            tile = Image.new("RGB", (TILE, TILE), (224, 222, 214))
        stitched.paste(tile, ((tx - tx0) * TILE, (ty - ty0) * TILE))

# Crop the stitched mosaic to the exact 16:9 window (in global-pixel coords)
ox, oy = tx0 * TILE, ty0 * TILE
cropped = stitched.crop((int(round(wx0 - ox)), int(round(wy_top - oy)), int(round(wx1 - ox)), int(round(wy_bot - oy))))

# --- Plot --------------------------------------------------------------------
sns.set_theme(style="white", font_scale=1.0)

fig = plt.figure(figsize=(8, 4.5), dpi=400)  # → 3200 × 1800 px
fig.patch.set_facecolor(PAGE_BG)
ax = fig.add_axes([0, 0, 1, 1])  # full-bleed map
ax.set_axis_off()

# The tiles have no dark variant: the same tiles, translucent over the page color
# in both themes, so the map stays quieter than the data and the dark page stays dark.
TILE_ALPHA = 0.5 if THEME == "light" else 0.32
ax.imshow(cropped, extent=[wx0, wx1, wy_bot, wy_top], aspect="auto", alpha=TILE_ALPHA, zorder=0)
ax.set_xlim(wx0, wx1)
ax.set_ylim(wy_bot, wy_top)

norm = Normalize(vmin=df["temperature"].min(), vmax=df["temperature"].max())

# Faint dark outer ring behind every marker. The white edge alone leaves the
# near-midpoint markers (off-white fill) low-contrast on the pale OSM tiles; this
# thin INK_SOFT ring guarantees a clean separation from the background for all
# temperatures. Sizes mirror seaborn's linear (170→560) size mapping, scaled up.
ring_size = 170 + (df["temperature"] - df["temperature"].min()) / (
    df["temperature"].max() - df["temperature"].min()
) * (560 - 170)
ax.scatter(
    df["gx"], df["gy"], s=ring_size * 1.16, facecolors="none", edgecolors=INK_SOFT, linewidths=0.9, alpha=0.6, zorder=2
)

sns.scatterplot(
    data=df,
    x="gx",
    y="gy",
    hue="temperature",
    size="temperature",
    sizes=(170, 560),
    palette=imprint_div,
    hue_norm=norm,
    edgecolor="white",
    linewidth=1.8,
    alpha=0.92,
    ax=ax,
    legend=False,
    zorder=3,
)

# Station labels with theme-adaptive callout boxes
LABEL_FONT = 8.5
LABEL_PAD = 0.25 * LABEL_FONT  # box padding in points (boxstyle pad is in font-size units)
LABEL_GAP = 3.0  # points between a circle's outer ring and its name plate (about 17 px)
ring_radius = np.sqrt(ring_size * 1.16) / 2 + 0.45  # outer edge of each circle in points
for _, row in df.iterrows():
    dx = row["side"] * (ring_radius[_] + LABEL_GAP + LABEL_PAD)
    ax.annotate(
        row["name"],
        (row["gx"], row["gy"]),
        xytext=(dx, row["dy"]),
        textcoords="offset points",
        fontsize=LABEL_FONT,
        ha="left" if row["side"] > 0 else "right",
        va="center",
        color=INK,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.85},
        zorder=4,
    )

# Title banner (overlaid on the full-bleed map, theme-adaptive box)
title = "Bay Area Weather Stations · map-tile-background · python · seaborn · anyplot.ai"
ax.text(
    0.5,
    0.955,
    title,
    transform=ax.transAxes,
    ha="center",
    va="center",
    fontsize=round(14 * 67 / len(title)),
    fontweight="bold",
    color=INK,
    bbox={"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.93},
    zorder=6,
)

# Colorbar in a translucent panel, bottom-left (over Pacific water — no markers there)
panel = ax.inset_axes([0.025, 0.04, 0.30, 0.13], zorder=5)
panel.set_facecolor(ELEVATED_BG)
panel.patch.set_alpha(0.92)
panel.set_xticks([])
panel.set_yticks([])
for spine in panel.spines.values():
    spine.set_edgecolor(INK_SOFT)
    spine.set_linewidth(0.6)

cax = ax.inset_axes([0.05, 0.095, 0.25, 0.022], zorder=6)
sm = plt.cm.ScalarMappable(cmap=imprint_div, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.6)
cbar.ax.tick_params(labelsize=7, color=INK_SOFT, labelcolor=INK_SOFT, length=2)
ax.text(
    0.175,
    0.147,
    "Temperature (°C)",
    transform=ax.transAxes,
    ha="center",
    va="center",
    fontsize=8.5,
    fontweight="bold",
    color=INK,
    zorder=7,
)

# Basemap credit (USGS tiles), bottom-right, with the data caption beside it
credit = ax.text(
    0.99,
    0.025,
    "Basemap: USGS The National Map",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=8,
    color=INK,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
    zorder=6,
)
fig.canvas.draw()
credit_left = ax.transAxes.inverted().transform(credit.get_bbox_patch().get_window_extent().p0)[0]
ax.text(
    credit_left - 0.012,
    0.025,
    "Illustrative temperatures, not measurements.",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=8,
    color=INK,
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
    zorder=6,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
