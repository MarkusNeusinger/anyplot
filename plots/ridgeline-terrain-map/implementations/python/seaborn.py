""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.ndimage import gaussian_filter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the single line color of every profile

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
PEAK_RISE = 12.0  # the highest point rises this many profile spacings above its own baseline

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("elevation_grid.csv")
np.random.seed(42)
east_km = np.linspace(0, 64, 320)
north_km = np.linspace(0, 36, 72)
gx, gy = np.meshgrid(east_km, north_km)
peaks = [(21, 23, 1900, 4.0), (27, 15, 1250, 3.2), (43, 24, 1600, 3.8), (13, 14, 800, 3.5), (51, 15, 900, 3.4)]
terrain = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
noise = gaussian_filter(np.random.normal(size=gx.shape), sigma=(3, 8))  # about 1.5 km in both directions
terrain += 110 * noise / noise.std()
shore = np.hypot((gx - 32) / 26, (gy - 18) / 14.5)
terrain = terrain + 600 * (1 - shore**2) - 60
terrain -= 650 * np.exp(-((gx - 34) ** 2 / 18 + (gy - 19) ** 2 / 6))  # valley of the reservoir
basin = np.hypot((gx - 34) / 4.2, (gy - 19) / 2.4) < 1  # the dam closes the valley at the basin's rim
terrain = np.where(basin, np.maximum(terrain, 420), terrain)  # reservoir surface at 420 m
terrain = np.where(terrain > 0, terrain, np.nan)  # sea
df = pd.DataFrame({EAST: gx.ravel(), NORTH: gy.ravel(), ELEVATION: terrain.ravel()})

# Plot: reads only df and the constants above
profiles = np.sort(df[NORTH].dropna().unique())[::-1]  # north first, so each nearer ridge is drawn on top
spacing = np.median(np.diff(np.sort(profiles)))
height_km_per_m = PEAK_RISE * spacing / df[ELEVATION].max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.03, right=0.97, top=0.9, bottom=0.1)
for depth, north in enumerate(profiles):
    profile = df[df[NORTH] == north].sort_values(EAST)
    land = profile[ELEVATION].notna() & profile[EAST].notna()
    ridge = north + profile[ELEVATION] * height_km_per_m
    ax.fill_between(
        profile[EAST], north, ridge, where=land, color=PAGE_BG, linewidth=0, interpolate=False, zorder=2 * depth
    )
    if not land.any():  # a profile entirely at sea has no line
        continue
    coast_runs = (land != land.shift()).cumsum()  # one id per stretch of land between two coasts
    sns.lineplot(
        x=profile[EAST][land],
        y=ridge[land],
        units=coast_runs[land],
        estimator=None,
        color=BRAND,
        linewidth=0.75,
        ax=ax,
        zorder=2 * depth + 1,
    )

ax.set_xlim(df[EAST].min(), df[EAST].max())
ax.set_ylim(df[NORTH].min() - spacing, (df[NORTH] + df[ELEVATION] * height_km_per_m).max() + spacing)
ax.set_axis_off()

# Vertical exaggeration: page length of 1 km of height over page length of 1 km west to east
page_per_north_km = ax.transData.transform((0, 1))[1] - ax.transData.transform((0, 0))[1]
page_per_east_km = ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]
exaggeration = 1000 * height_km_per_m * page_per_north_km / page_per_east_km

# Style
title = "Ridge Map of an Invented Island · ridgeline-terrain-map · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, pad=10)
fig.text(
    0.03,
    0.04,
    "Invented landscape computed in code · flat inland stretches: a dammed reservoir",
    fontsize=8,
    color=INK_SOFT,
    ha="left",
)
fig.text(0.97, 0.04, f"Vertical exaggeration {exaggeration:.1f}×", fontsize=8, color=INK_SOFT, ha="right")

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
