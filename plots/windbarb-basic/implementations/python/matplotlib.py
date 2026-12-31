""" anyplot.ai
windbarb-basic: Wind Barb Plot for Meteorological Data
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-31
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
BARB_INCREMENTS = {"half": 5, "full": 10, "flag": 50}  # knots per half barb, full barb and pennant
BARB_SIZES = {"emptybarb": 0.15, "spacing": 0.2, "height": 0.45}
KEY_ENTRIES = [("Calm (< 2.5 kt)", 0), ("Half: 5 kt", 5), ("Full: 10 kt", 10), ("Pennant: 50 kt", 50)]

# Columns: set these to your table's column names
LONGITUDE = "Longitude (°E)"  # role: x
LATITUDE = "Latitude (°N)"  # role: y
WIND_U = "Zonal wind u (kt)"  # role: u
WIND_V = "Meridional wind v (kt)"  # role: v

# Data: replace this block with your own table, for example df = pd.read_csv("stations.csv")
np.random.seed(42)

# Surface wind observations on a 10 x 6 station grid (120-129°E, 25-30°N)
lon, lat = np.meshgrid(np.arange(120, 130), np.arange(25, 31))
lon = lon.flatten()
lat = lat.flatten()

# Westerly mid-latitude pattern with spatial coherence, wind components in knots
u = 15 + 10 * np.sin((lon - 120) * 0.5) + np.random.uniform(-5, 5, size=lon.shape)
v = 5 + 8 * np.cos((lat - 25) * 0.8) + np.random.uniform(-5, 5, size=lat.shape)

# Calm winds (< 2.5 knots)
calm_indices = [0, 25, 45]
u[calm_indices] = np.random.uniform(-1, 1, size=len(calm_indices))
v[calm_indices] = np.random.uniform(-1, 1, size=len(calm_indices))

# Strong winds with pennants (50+ knots)
strong_indices = [12, 38, 55]
u[strong_indices] = 40 + np.random.uniform(0, 15, size=len(strong_indices))
v[strong_indices] = 30 + np.random.uniform(0, 10, size=len(strong_indices))

df = pd.DataFrame({LONGITUDE: lon, LATITUDE: lat, WIND_U: u, WIND_V: v})

# Plot: reads only df and the constants above
fig, (ax, key_ax) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, gridspec_kw={"width_ratios": [4, 1.2], "wspace": 0.04}
)
ax.set_facecolor(PAGE_BG)
barb_style = {"length": 5.5, "barb_increments": BARB_INCREMENTS, "sizes": BARB_SIZES, "linewidth": 1.4}

ax.barbs(df[LONGITUDE], df[LATITUDE], df[WIND_U], df[WIND_V], color=IMPRINT_PALETTE[0], **barb_style)

# Style
ax.set_xlabel(LONGITUDE, fontsize=10, color=INK)
ax.set_ylabel(LATITUDE, fontsize=10, color=INK)
ax.set_title(
    "windbarb-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, loc="left"
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.10, linewidth=0.8, color=INK)

# Margin keeps the barbs whole at the axes edges
ax.set_xlim(df[LONGITUDE].min() - 1.0, df[LONGITUDE].max() + 1.0)
ax.set_ylim(df[LATITUDE].min() - 0.8, df[LATITUDE].max() + 0.8)

# Key: the notation drawn with the same barbs as the data, in its own panel beside the plot
key_ax.set_facecolor(ELEVATED_BG)
key_ax.set_xlim(0, 1)
key_ax.set_ylim(-0.5, len(KEY_ENTRIES) - 0.5)
key_ax.set_xticks([])
key_ax.set_yticks([])
for spine in key_ax.spines.values():
    spine.set_color(INK_SOFT)
key_ax.set_title("Key", fontsize=10, color=INK)
for i, (label, speed) in enumerate(KEY_ENTRIES):
    row = len(KEY_ENTRIES) - 1 - i
    key_ax.barbs(0.3, row, speed, 0, color=IMPRINT_PALETTE[0], **barb_style)
    key_ax.text(0.4, row, label, fontsize=8, color=INK_SOFT, va="center", ha="left", wrap=True)

# Save
plt.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
