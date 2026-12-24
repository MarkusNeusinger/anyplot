""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.ndimage import gaussian_filter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the one line color of every profile

# Constants
WIDTH, HEIGHT = 3200, 1800
MARGIN = 70  # page margin in px on every side
SPACING = 24  # pygal's gap between the title band, the plot and the caption band
TITLE_SIZE = 59  # 66 scaled to the 75-character title
RIDGE_ROWS = 30  # the highest peak rises about this many profile spacings above its baseline

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: replace this block with your own table, for example df = pd.read_csv("terrain_profiles.csv")
np.random.seed(42)
east_km = np.round(np.arange(0, 60, 0.2), 1)
north_km = np.round(np.arange(0, 36, 0.5), 1)
gx, gy = np.meshgrid(east_km, north_km)
noise = gaussian_filter(np.random.normal(size=gx.shape), sigma=(3, 9))
noise /= noise.std()
fine = gaussian_filter(np.random.normal(size=gx.shape), sigma=(1, 2.5))
fine /= fine.std()
# Island outline: an ellipse whose coast is roughened by the smooth noise
shore = 1 - ((gx - 30) / 24) ** 2 - ((gy - 17.5) / 14) ** 2 + 0.1 * noise
peaks = [(19, 21, 1420, 4.5), (31, 24, 1130, 3.5), (42, 15, 980, 4.0), (11, 13, 640, 3.5), (49, 22, 560, 3.0)]
relief = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)
elevation = relief * np.clip(shore, 0, 1) ** 0.4 + 260 * shore + 60 * noise + 25 * fine
# Basin below the northern peaks, flooded to a flat lake surface just under its lowest shore
basin = np.hypot((gx - 26) / 3.8, (gy - 16) / 2.0) + 0.15 * noise
lake_level = np.round(elevation[(basin >= 1) & (basin < 1.3)].min() - 15)
rim = np.clip((basin - 1) / 0.6, 0, 1)
shoreline = lake_level + 1 + (np.maximum(elevation, lake_level + 1) - lake_level - 1) * rim
elevation = np.where(basin < 1, lake_level, np.where(basin < 1.6, shoreline, elevation))
elevation = np.where((shore > 0) & (elevation > 0), np.round(elevation, 1), np.nan)
df = pd.DataFrame({EAST: gx.ravel(), NORTH: gy.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
land = df.dropna(subset=[EAST, NORTH, ELEVATION])
profile_rows = np.sort(land[NORTH].unique())
row_gap = float(np.median(np.diff(profile_rows))) if len(profile_rows) > 1 else 1.0
peak_km = max(float(land[ELEVATION].max()) / 1000, 1e-3)
x_pad = 0.02 * max(land[EAST].max() - land[EAST].min(), 1e-3)
x_lo, x_hi = land[EAST].min() - x_pad, land[EAST].max() + x_pad

# One height scale for every profile: page units (km north) per km of elevation
lift_target = RIDGE_ROWS * row_gap / peak_km
y_lo = profile_rows[0] - row_gap
y_hi = (land[NORTH] + land[ELEVATION].clip(lower=0) / 1000 * lift_target).max() + row_gap

# Vertical exaggeration from the plot area pygal lays out (no legend, no axis labels)
plot_w = WIDTH - 2 * MARGIN
plot_h = HEIGHT - 2 * MARGIN - 2 * (SPACING + TITLE_SIZE)
px_per_km_east = plot_w / (x_hi - x_lo)
px_per_page_unit = plot_h / (y_hi - y_lo)
exaggeration = max(1, math.floor(lift_target * px_per_page_unit / px_per_km_east))
lift = exaggeration * px_per_km_east / px_per_page_unit

# North to south, every unbroken land run of a profile becomes one list of (x, page y) points
profiles = df.dropna(subset=[NORTH, EAST]).sort_values([NORTH, EAST])
runs = []
for north in profile_rows[::-1]:
    profile = profiles[profiles[NORTH] == north]
    run_id = profile[ELEVATION].isna().cumsum()
    for _, run in profile[profile[ELEVATION].notna()].groupby(run_id, sort=False):
        runs.append((north, list(zip(run[EAST], north + run[ELEVATION] / 1000 * lift, strict=True))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    # Each land run is a page-colored fill, then its brand-green line; one pair per run,
    # because pygal invents darker shades once the series outnumber the colors
    colors=(PAGE_BG, BRAND) * max(len(runs), 1),
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width="5",
    stroke_width_hover="7",
    title_font_size=TITLE_SIZE,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title="Kestrel Isle Trail Poster · ridgeline-terrain-map · python · pygal · anyplot.ai",
    x_title=(f"Invented landscape, Kestrel Isle does not exist  ·  vertical exaggeration {exaggeration}×"),
    margin=MARGIN,
    spacing=SPACING,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    zero=y_lo,
    print_values=False,
)

# North to south: each nearer profile is drawn later and its fill hides the ridges behind it
for north, points in runs:
    chart.add(None, points, fill=True)
    chart.add(f"{north:g} km north", points, stroke_style={"linejoin": "round"})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
