""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the one line colour of every profile

# Constants
PEAK_RISE = 11.0  # the highest summit lifts its profile by this many profile spacings
HEIGHT_UNITS_PER_KM = 1000  # elevation in m, distances in km

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# An invented island, the backdrop of a concert-tour poster: a few Gaussian peaks,
# smooth noise, sea around it and one lake in an inland basin
np.random.seed(42)
east = np.linspace(0, 64, 320)
north = np.linspace(0, 36, 60)
ex, ny = np.meshgrid(east, north)
peaks = [(20, 21, 1500, 4.0), (28, 16, 1100, 3.5), (42, 21, 1650, 4.5), (13, 13, 700, 3.5), (50, 13, 800, 3.0)]
terrain = sum(h * np.exp(-((ex - px) ** 2 + (ny - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
shelf = 700 * np.exp(-((((ex - 32) / 25) ** 2 + ((ny - 18) / 13) ** 2) ** 2))
noise = gaussian_filter(np.random.normal(0, 1, ex.shape), sigma=(1.5, 6.0))
basin = -650 * np.exp(-(((ex - 31) / 3.6) ** 2 + ((ny - 24) / 2.2) ** 2))
elevation = terrain + shelf + basin + 90 * noise / noise.std() - 260
basin_reach = np.hypot((ex - 31) / 6, (ny - 24) / 4)
lake_level = np.round(elevation[(basin_reach > 0.9) & (basin_reach < 1.0)].min() - 30, -1)
lake = (basin_reach < 1) & (elevation < lake_level)
elevation = np.where(lake, lake_level, elevation)
elevation = np.where(np.hypot((ex - 32) / 31, (ny - 18) / 17.5) < 1, elevation, np.nan)
elevation = np.where(elevation > 0, elevation, np.nan)
df = pd.DataFrame({EAST: ex.ravel(), NORTH: ny.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
rows = df.sort_values([NORTH, EAST], ascending=[False, True])
profile_rows = sorted(rows[NORTH].dropna().unique())
spacing = np.median(np.diff(profile_rows)) if len(profile_rows) > 1 else 1.0
top_height = np.nanmax(rows[ELEVATION].to_numpy(dtype=float))
gain = PEAK_RISE * spacing / top_height  # page units of north per unit of elevation, one for all profiles
ridge_top = (rows[NORTH] + rows[ELEVATION].astype(float) * gain).max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.035, right=0.965, top=0.9, bottom=0.1)
ax.set_facecolor(PAGE_BG)

# North to south: each nearer profile is drawn later and its page-coloured fill hides the ones behind
for depth, (y_value, profile) in enumerate(rows.groupby(NORTH, sort=False)):
    lifted = y_value + profile[ELEVATION].to_numpy(dtype=float) * gain
    ax.fill_between(profile[EAST], y_value, lifted, color=PAGE_BG, linewidth=0, zorder=2 * depth + 1)
    ax.plot(profile[EAST], lifted, color=BRAND, linewidth=1.1, solid_capstyle="round", zorder=2 * depth + 2)

land = rows.dropna(subset=[ELEVATION])
x_min, x_max = land[EAST].min(), land[EAST].max()
x_pad = 0.01 * (x_max - x_min)
x_min, x_max = x_min - x_pad, x_max + x_pad
ax.set_xlim(x_min, x_max)
ax.set_ylim(land[NORTH].min() - spacing, ridge_top + spacing)
ax.set_axis_off()

# Vertical exaggeration: page length of 1 km of height over page length of 1 km west to east
box = ax.get_window_extent()
page_per_east = box.width / (x_max - x_min)
page_per_north = box.height / np.ptp(ax.get_ylim())
exaggeration = gain * HEIGHT_UNITS_PER_KM * page_per_north / page_per_east

# Style
title = "Isle of Corrvane Relief · ridgeline-terrain-map · python · matplotlib · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_size, fontweight="medium", color=INK, y=0.965)
fig.text(0.035, 0.045, "Invented island, not a real place", fontsize=8, color=INK_SOFT, ha="left", va="center")
fig.text(
    0.965, 0.045, f"Vertical exaggeration ×{exaggeration:.1f}", fontsize=8, color=INK_SOFT, ha="right", va="center"
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
