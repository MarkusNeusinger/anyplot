""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the ridge outline and the summit markers use position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Atmosphere: the silhouette is darker than the sky in both themes (spec: dark solid fill against the sky)
MOUNTAIN_FILL = "#2C3E50" if THEME == "light" else "#070B10"
SKY_COLOR = "#B8D4E8" if THEME == "light" else "#24415F"

# Constants
COMPASS = ["WSW", "W", "NW", "N", "NE"]  # bearing names spread evenly over the viewing range
ANCHOR = "Matterhorn"  # the focal summit, drawn with the larger label

# Columns: set these to your table's column names
BEARING = "Bearing"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak
SUMMITS = "Summit elevation (m)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per skyline sample; summit rows carry the peak name and the summit elevation.
np.random.seed(42)
peak_records = [
    ("Matterhorn", 22, 4478, 11, 14),
    ("Dent Blanche", 46, 4358, 16, 12),
    ("Ober Gabelhorn", 64, 4063, 10, 8),
    ("Zinalrothorn", 80, 4221, 12, 10),
    ("Weisshorn", 96, 4506, 14, 16),
    ("Dom", 122, 4545, 12, 10),
    ("Täschhorn", 132, 4491, 8, 6),
    ("Alphubel", 144, 4206, 10, 12),
    ("Allalinhorn", 156, 4027, 10, 8),
    ("Rimpfischhorn", 170, 4199, 9, 11),
    ("Strahlhorn", 184, 4190, 12, 10),
    ("Monte Rosa", 212, 4634, 16, 14),
    ("Liskamm", 230, 4527, 10, 12),
    ("Castor", 244, 4223, 7, 7),
    ("Pollux", 252, 4092, 6, 8),
    ("Breithorn", 268, 4164, 14, 10),
]  # (name, bearing, elevation, left flank width, right flank width) — asymmetric, steep, angular
minor_peaks = [
    (9, 3440),
    (33, 3490),
    (56, 3520),
    (73, 3460),
    (88, 3540),
    (108, 3500),
    (138, 3470),
    (162, 3510),
    (198, 3490),
    (224, 3530),
    (258, 3450),
    (280, 3480),
]
base_elev = 3000.0
summit_angles = np.array([rec[1] for rec in peak_records], dtype=float)
angle = np.union1d(np.linspace(0, 290, 1600), summit_angles)
skyline = np.full_like(angle, base_elev)

# Piecewise-linear tent functions (triangular peaks, never Gaussians)
for _, pk_angle, pk_elev, lw, rw in peak_records:
    left_rise = base_elev + (pk_elev - base_elev) * np.maximum(0.0, 1.0 - (pk_angle - angle) / lw)
    right_fall = base_elev + (pk_elev - base_elev) * np.maximum(0.0, 1.0 - (angle - pk_angle) / rw)
    skyline = np.maximum(skyline, np.where(angle <= pk_angle, left_rise, right_fall))

# Minor ridge bumps and rocky notches between the major summits
for mp_angle, mp_elev in minor_peaks:
    w = np.random.uniform(3, 7)
    skyline = np.maximum(
        skyline, base_elev + (mp_elev - base_elev) * np.maximum(0.0, 1.0 - np.abs(angle - mp_angle) / w)
    )

# Organic roughness along the ridges, then the summits pinned to their true elevation
roughness = np.cumsum(np.random.randn(len(angle))) * 0.5
skyline = np.maximum(skyline + roughness - roughness.mean(), 2870.0)

df = pd.DataFrame({BEARING: angle, ELEVATION: skyline, PEAK: pd.Series([None] * len(angle), dtype="object")})
for pk_name, pk_angle, pk_elev, _, _ in peak_records:
    row = np.flatnonzero(angle == pk_angle)[0]
    df.loc[row, [ELEVATION, PEAK]] = [float(pk_elev), pk_name]
df[SUMMITS] = df[ELEVATION].where(df[PEAK].notna())

# Plot
summits = df[df[PEAK].notna()].copy()
n_summits = len(summits)

# Axes derive from the data: the ridgeline sits in the upper part, label rows fill the sky above it
x_min, x_max = df[BEARING].min(), df[BEARING].max()
top = df[ELEVATION].max()
y_min = np.floor(df[ELEVATION].min() / 100) * 100 - 100
y_max = top * 1.295
y_breaks = np.arange(np.ceil(y_min / 500) * 500, top, 500)
compass_breaks = np.linspace(x_min, x_max, len(COMPASS))

# Stagger labels into three rows (heights relative to the highest summit) so clustered summits stay clear
label_rows = [top * 1.219, top * 1.155, top * 1.09]
min_dx = (x_max - x_min) * 0.09
placed = []
label_y_values = []
for pk_angle in summits[BEARING]:
    chosen = label_rows[-1]
    for ry in label_rows:
        if not any(abs(pk_angle - pa) < min_dx and pr == ry for pa, pr in placed):
            chosen = ry
            break
    label_y_values.append(chosen)
    placed.append((pk_angle, chosen))

LABEL_Y, ELEV_Y, ELEV_TEXT, LEADER_END = "label_y", "elev_y", "elev_text", "leader_end"
summits[LABEL_Y] = label_y_values
summits[ELEV_Y] = summits[LABEL_Y] - top * 0.028
summits[LEADER_END] = summits[ELEV_Y] - top * 0.012  # leader stops below the label block
summits[ELEV_TEXT] = summits[SUMMITS].round().astype(int).astype(str) + " m"
anchor_df = summits[summits[PEAK] == ANCHOR]
other_df = summits[summits[PEAK] != ANCHOR]

# Title scaled for length (formula: round(16 * 67 / n), floor=11)
TITLE = "Wallis Panorama from Gornergrat · area-mountain-panorama · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(TITLE)))
subtitle = f"Pennine Alps 4000-m summits · {n_summits} labeled peaks from Gornergrat (3089 m)"

plot = (
    ggplot()
    # Dark mountain silhouette with a brand-green ridge outline
    + geom_area(data=df, mapping=aes(x=BEARING, y=ELEVATION), fill=MOUNTAIN_FILL, color=BRAND, size=0.8, alpha=1.0)
    # Leader lines from each summit up to its label
    + geom_segment(
        data=summits, mapping=aes(x=BEARING, y=ELEVATION, xend=BEARING, yend=LEADER_END), color=INK_SOFT, size=0.4
    )
    # Summit markers — hover tooltips are lets-plot's interactive HTML differentiator
    + geom_point(
        data=other_df,
        mapping=aes(x=BEARING, y=ELEVATION),
        color=BRAND,
        size=2.5,
        tooltips=layer_tooltips().line(f"@{{{PEAK}}}").line(f"@{ELEV_TEXT}"),
    )
    # Anchor summit — a larger marker with a page-colored halo makes it the focal point
    + geom_point(
        data=anchor_df,
        mapping=aes(x=BEARING, y=ELEVATION),
        color=BRAND,
        fill=PAGE_BG,
        shape=21,
        size=5.5,
        stroke=1.6,
        tooltips=layer_tooltips().line(f"@{{{PEAK}}}").line(f"@{ELEV_TEXT}"),
    )
    # Peak names
    + geom_text(
        data=other_df, mapping=aes(x=BEARING, y=LABEL_Y, label=PEAK), size=3.5, color=INK, fontface="bold", vjust=0.0
    )
    # Anchor summit — larger for focal emphasis
    + geom_text(
        data=anchor_df, mapping=aes(x=BEARING, y=LABEL_Y, label=PEAK), size=4.5, color=INK, fontface="bold", vjust=0.0
    )
    # Elevation sub-labels below each peak name
    + geom_text(data=summits, mapping=aes(x=BEARING, y=ELEV_Y, label=ELEV_TEXT), size=3.0, color=INK_SOFT, vjust=0.0)
    + scale_x_continuous(name=BEARING, breaks=compass_breaks, labels=COMPASS, limits=[x_min, x_max], expand=[0, 0])
    + scale_y_continuous(name=ELEVATION, breaks=y_breaks, limits=[y_min, y_max], expand=[0, 0])
    + labs(title=TITLE, subtitle=subtitle)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=SKY_COLOR, size=0),
        panel_grid_major_y=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_blank(),
        axis_ticks_x=element_line(color=INK_SOFT),
        axis_ticks_y=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK),
        plot_subtitle=element_text(size=10, color=INK_MUTED),
        plot_margin=[40, 40, 20, 20],
    )
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
