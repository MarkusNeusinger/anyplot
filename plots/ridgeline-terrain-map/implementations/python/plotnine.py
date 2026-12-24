""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_ribbon,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from scipy.ndimage import gaussian_filter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the one line color of every profile

# Constants
RIDGE_RISE = 16  # the highest peak lifts its line by this many profile spacings

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("terrain_grid.csv")
np.random.seed(42)
east = np.linspace(0, 96, 320)
north = np.linspace(0, 52, 72)
gx, gy = np.meshgrid(east, north)
peaks = [  # (east km, north km, height m, spread km) of an invented field-station island
    (30, 31, 1580, 3.2),
    (38, 27, 1240, 2.6),
    (47, 33, 1890, 3.4),
    (56, 28, 1360, 2.8),
    (64, 35, 1120, 3.0),
    (72, 25, 940, 2.6),
    (20, 22, 720, 2.4),
    (52, 17, 610, 2.2),
]
terrain = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
coarse = gaussian_filter(np.random.normal(0, 1, gx.shape), sigma=(3, 14))
fine = gaussian_filter(np.random.normal(0, 1, gx.shape), sigma=(1.2, 5))
shore = np.hypot((gx - 47) / 41, (gy - 26) / 21)
basin = 520 * np.exp(-(((gx - 42) / 6.5) ** 2 + ((gy - 20) / 2.6) ** 2))
elevation = terrain + 450 * coarse + 220 * fine + 700 * (1 - shore**2) - basin - 60
near_basin = np.hypot((gx - 42) / 9, (gy - 20) / 3.5) < 1
lake_level = np.round(elevation[near_basin].min() + 220, 0)
lake = near_basin & (elevation < lake_level)  # the basin fills up to one flat water surface
elevation[lake] = lake_level
elevation[elevation <= 0] = np.nan  # sea
df = pd.DataFrame({EAST: gx.ravel(), NORTH: gy.ravel(), ELEVATION: np.round(elevation.ravel(), 1)})

# Plot: reads only df and the constants above
profiles = df.sort_values([NORTH, EAST], ascending=[False, True]).reset_index(drop=True)
north_values = np.sort(profiles[NORTH].unique())
spacing = np.median(np.diff(north_values)) if len(north_values) > 1 else 1.0
top_elevation = profiles[ELEVATION].max()
height_scale = RIDGE_RISE * spacing / top_elevation  # page km per m of height, one scale for every profile
exaggeration = height_scale * 1000  # page length of 1 km of height / page length of 1 km west-east

land = profiles.dropna(subset=[ELEVATION]).copy()
# A new segment starts at each new profile and after every stretch of sea, so the line ends at the coast
new_profile = land[NORTH].ne(land[NORTH].shift())
gap = land.index.to_series().diff().ne(1)
land["segment"] = (new_profile | gap).cumsum()  # increasing north to south: southern ridges draw last
land["baseline"] = land[NORTH]
land["ridge"] = land[NORTH] + land[ELEVATION] * height_scale

# The view frames the land itself, so open sea around the coast takes no canvas
frame = land if len(land) else profiles
x_min, x_max = frame[EAST].min(), frame[EAST].max()
y_min = frame[NORTH].min()
y_max = max(frame[NORTH].max(), land["ridge"].max()) if len(land) else frame[NORTH].max()
note_y = y_min - spacing * 1.5

title = "Isla Brumosa Field Station · ridgeline-terrain-map · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot(land, aes(x=EAST, ymin="baseline", ymax="ridge", group="segment"))
    + geom_ribbon(fill=PAGE_BG, color=BRAND, size=0.55, outline_type="upper")
    + annotate(
        "text",
        x=x_min,
        y=note_y,
        label="Invented landscape, computed from Gaussian peaks and smooth noise",
        ha="left",
        va="top",
        size=8,
        color=INK_MUTED,
    )
    + annotate(
        "text",
        x=x_max,
        y=note_y,
        label=f"Vertical exaggeration {exaggeration:.1f}×",
        ha="right",
        va="top",
        size=8,
        color=INK_MUTED,
    )
    + scale_x_continuous(expand=(0.01, 0))
    + scale_y_continuous(expand=(0.02, 0))
    + coord_fixed(ratio=1, xlim=(x_min, x_max), ylim=(note_y - spacing * 2, y_max))
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, color=INK, ha="center", margin={"b": 6}),
        legend_position="none",
        axis_text=element_blank(),
        axis_title=element_blank(),
        panel_grid=element_blank(),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
