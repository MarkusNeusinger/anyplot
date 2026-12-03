"""anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-19
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BARB_INCREMENTS = {"half": 5, "full": 10, "flag": 50}  # knots per half barb, full barb, pennant
BARB_SIZES = {"emptybarb": 0.15, "spacing": 0.15, "height": 0.5}
CALM_LIMIT = 2.5  # winds below this many knots are calm

# Columns: set these to your table's column names
LON = "Longitude (°E)"  # role: x
LAT = "Latitude (°N)"  # role: y
U = "Eastward wind (kt)"  # role: u
V = "Northward wind (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("winds.csv")
# Surface wind observations from a western Pacific weather station network
np.random.seed(42)
lon, lat = np.meshgrid(np.arange(120, 130, 1), np.arange(25, 31, 1))
lon = lon.flatten()
lat = lat.flatten()

# Westerly pattern with spatial coherence (knots)
u = 15 + 10 * np.sin((lon - 120) * 0.5) + np.random.uniform(-5, 5, size=lon.shape)
v = 5 + 8 * np.cos((lat - 25) * 0.8) + np.random.uniform(-5, 5, size=lat.shape)

# Calm winds
calm_indices = [0, 25, 45]
u[calm_indices] = np.random.uniform(-1, 1, size=len(calm_indices))
v[calm_indices] = np.random.uniform(-1, 1, size=len(calm_indices))

# Strong winds with pennants
strong_indices = [12, 38, 55]
u[strong_indices] = 40 + np.random.uniform(0, 15, size=len(strong_indices))
v[strong_indices] = 30 + np.random.uniform(0, 10, size=len(strong_indices))

df = pd.DataFrame({LON: lon, LAT: lat, U: u, V: v})

# Plot: reads only df and the constants above
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes((0.075, 0.13, 0.695, 0.76), facecolor=PAGE_BG)
ax.barbs(
    df[LON],
    df[LAT],
    df[U],
    df[V],
    length=6.5,
    barb_increments=BARB_INCREMENTS,
    color=IMPRINT_PALETTE[0],
    linewidth=1.4,
    sizes=BARB_SIZES,
)

ax.set_xlabel(LON, fontsize=10, color=INK)
ax.set_ylabel(LAT, fontsize=10, color=INK)
ax.set_title("windbarb-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.10, linewidth=0.8, color=INK)
ax.set_xlim(df[LON].min() - 0.5, df[LON].max() + 0.5)
ax.set_ylim(df[LAT].min() - 0.5, df[LAT].max() + 0.5)

# Key: real barbs beside the plot, drawn with the same notation as the data
key_rows = [("Calm (< 2.5 kt)", 0.0), ("Half barb = 5 kt", 5.0), ("Full barb = 10 kt", 10.0), ("Pennant = 50 kt", 50.0)]
key = fig.add_axes((0.795, 0.30, 0.195, 0.42), facecolor=ELEVATED_BG)
key.set_xlim(0, 1)
key.set_ylim(-0.5, len(key_rows) - 0.5)
key.set_xticks([])
key.set_yticks([])
for spine in key.spines.values():
    spine.set_color(INK_SOFT)
key.set_title("Key", fontsize=9, color=INK, loc="left")
for i, (label, speed) in enumerate(key_rows):
    row = len(key_rows) - 1 - i
    key.barbs(
        [0.30],
        [row],
        [speed],
        [0.0],
        length=6.5,
        barb_increments=BARB_INCREMENTS,
        color=IMPRINT_PALETTE[0],
        linewidth=1.4,
        sizes=BARB_SIZES,
    )
    key.text(0.44, row, label, fontsize=6, color=INK_SOFT, va="center", ha="left")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
