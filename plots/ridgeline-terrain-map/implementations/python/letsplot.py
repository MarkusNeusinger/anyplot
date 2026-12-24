"""anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    theme,
    theme_void,
)
from scipy.ndimage import gaussian_filter


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the one line color of every profile

# Constants
PEAK_RISE_PROFILES = 16  # the highest point rises this many profile spacings above its baseline

# Columns: set these to your table's column names
EAST = "x_km"  # role: x_km
NORTH = "y_km"  # role: y_km
ELEVATION = "elevation_m"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("elevation_profiles.csv")
rng = np.random.default_rng(42)
east = np.linspace(0, 80, 320)
north = np.linspace(0, 36, 61)
grid_e, grid_n = np.meshgrid(east, north)
peaks = [(28, 20, 1650, 5.5, 4.5), (39, 15, 1250, 4.5, 4.0), (53, 22, 1150, 6.5, 4.5), (17, 16, 720, 6.0, 5.0)]
terrain = sum(
    amp * np.exp(-(((grid_e - ce) / se) ** 2 + ((grid_n - cn) / sn) ** 2) / 2) for ce, cn, amp, se, sn in peaks
)
terrain += 420 * np.exp(-((((grid_e - 40) / 32) ** 2 + ((grid_n - 18) / 13) ** 2) ** 2))
terrain += 700 * gaussian_filter(rng.normal(size=terrain.shape), sigma=4)
terrain -= 260 * np.exp(-(((grid_e - 46) / 3.5) ** 2 + ((grid_n - 11) / 1.6) ** 2))  # hollow for the lake
terrain -= 170
terrain -= 1500 * np.clip((grid_n - 28) / 8, 0, 1) ** 2  # the land sinks into open sea along the northern edge
basin = ((grid_e - 46) / 4.0) ** 2 + ((grid_n - 11) / 2.0) ** 2
rim = (basin > 1.0) & (basin < 1.8)
lake_level = terrain[rim].min()  # the water stands at the lowest point of the shore, so the shore is never lower
terrain[basin <= 1.0] = lake_level
elevation = np.where(terrain > 0, terrain, np.nan)
df = pd.DataFrame({EAST: grid_e.ravel(), NORTH: grid_n.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
# A point without a position has no place on the map; a missing elevation is sea
profiles = df.dropna(subset=[NORTH, EAST]).sort_values([NORTH, EAST], ascending=[False, True]).reset_index(drop=True)
spacing = np.median(np.diff(np.sort(profiles[NORTH].unique())))
height_km = profiles[ELEVATION] / 1000
exaggeration = max(round(PEAK_RISE_PROFILES * spacing / np.nanmax(height_km) * 2) / 2, 0.5)
profiles["baseline"] = profiles[NORTH]
profiles["ridge"] = profiles[NORTH] + height_km * exaggeration
# Each unbroken stretch of land on a profile is one run; the line breaks where the sea begins
land = profiles[ELEVATION].notna()
run_starts = land & ~(land.shift(fill_value=False) & (profiles[NORTH] == profiles[NORTH].shift()))
profiles["run"] = run_starts.cumsum()
profiles = profiles[land]

plot = ggplot() + coord_fixed(ratio=1)
for _, profile in profiles.groupby(NORTH, sort=False):
    plot += geom_ribbon(
        aes(x=EAST, ymin="baseline", ymax="ridge", group="run"),
        data=profile,
        fill=PAGE_BG,
        color=PAGE_BG,
        size=0,
        tooltips="none",
    )
    plot += geom_line(aes(x=EAST, y="ridge", group="run"), data=profile, color=BRAND, size=0.3, tooltips="none")

# Style
title = "ridgeline-terrain-map · python · letsplot · anyplot.ai"
plot += labs(
    title=title,
    subtitle="An invented island with a lake, computed from Gaussian peaks and smooth noise",
    caption=f"Vertical exaggeration {exaggeration:g}×: 1 km of height is drawn {exaggeration:g} times "
    "as long as 1 km from west to east",
)
plot += theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    plot_title=element_text(color=INK, size=16, face="bold"),
    plot_subtitle=element_text(color=INK_SOFT, size=11),
    plot_caption=element_text(color=INK_MUTED, size=10),
)
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
