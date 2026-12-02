"""anyplot.ai
radar-basic: Basic Radar Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import math
import os
import sys


# Prevent this file from shadowing the plotnine library when run from its own directory
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != os.path.abspath(os.path.dirname(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#C8C8C0" if THEME == "light" else "#4A4A44"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RING_STEP = 20  # value distance between concentric gridlines
LABEL_GAP = 1.15  # category labels sit this far beyond the outermost ring

# Columns: set these to your table's column names
CATEGORY = "Competency"  # role: category
VALUES = ["Alice", "Bob"]  # role: value
SERIES = "Employee"  # role: series
VALUE = "Score"  # role: extra
POS_X = "x"  # role: extra
POS_Y = "y"  # role: extra
GROUP = "group"  # role: extra
TEXT = "label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
competencies = ["Technical", "Communication", "Leadership", "Creativity", "Teamwork", "Problem Solving"]
df = pd.DataFrame({CATEGORY: competencies, VALUES[0]: [85, 70, 60, 90, 75, 80], VALUES[1]: [70, 85, 75, 65, 90, 70]})

# Plot: reads only df and the constants above
categories = df[CATEGORY].tolist()
groups = list(VALUES)
n = len(categories)
ring_max = math.ceil(np.nanmax(df[groups].to_numpy()) / RING_STEP) * RING_STEP
ring_values = list(range(RING_STEP, ring_max + 1, RING_STEP))
angle_of = {cat: i * 2 * math.pi / n - math.pi / 2 for i, cat in enumerate(categories)}


def to_xy(radius, angle):
    return radius * np.cos(angle), radius * np.sin(angle)


# Series polygons: each series repeats its first row to close the outline
shapes = []
for g in groups:
    rows = pd.DataFrame({CATEGORY: categories, SERIES: g, VALUE: df[g].to_numpy()})
    shapes.append(pd.concat([rows, rows.iloc[[0]]], ignore_index=True))
shape_df = pd.concat(shapes, ignore_index=True)
shape_df[POS_X], shape_df[POS_Y] = to_xy(shape_df[VALUE], shape_df[CATEGORY].map(angle_of))
vertex_df = shape_df.groupby(SERIES, sort=False).head(n)

# Concentric gridlines
ring_angles = np.linspace(0, 2 * math.pi, 101)
grid_df = pd.concat(
    [pd.DataFrame({GROUP: r, **dict(zip((POS_X, POS_Y), to_xy(r, ring_angles), strict=True))}) for r in ring_values],
    ignore_index=True,
)

# Spokes from the center to the outermost ring
spoke_df = pd.concat(
    [
        pd.DataFrame({GROUP: cat, POS_X: [0, ring_max * math.cos(a)], POS_Y: [0, ring_max * math.sin(a)]})
        for cat, a in angle_of.items()
    ],
    ignore_index=True,
)

# Category labels beyond the outer ring, ring values along the gap between the first two spokes
label_df = pd.DataFrame({TEXT: categories})
label_df[POS_X], label_df[POS_Y] = to_xy(ring_max * LABEL_GAP, np.array([angle_of[c] for c in categories]))
scale_angle = (angle_of[categories[0]] + angle_of[categories[1]]) / 2
scale_df = pd.DataFrame({TEXT: [str(v) for v in ring_values]})
scale_df[POS_X], scale_df[POS_Y] = to_xy(np.array(ring_values), scale_angle)

limit = ring_max * 1.38

plot = (
    ggplot()
    + geom_path(aes(x=POS_X, y=POS_Y, group=GROUP), data=grid_df, color=GRID_COLOR, size=0.25, linetype="dashed")
    + geom_path(aes(x=POS_X, y=POS_Y, group=GROUP), data=spoke_df, color=GRID_COLOR, size=0.25)
    + geom_polygon(aes(x=POS_X, y=POS_Y, fill=SERIES, group=SERIES), data=shape_df, alpha=0.25)
    + geom_path(aes(x=POS_X, y=POS_Y, color=SERIES, group=SERIES), data=shape_df, size=0.75)
    + geom_point(aes(x=POS_X, y=POS_Y, color=SERIES), data=vertex_df, size=2.5)
    + geom_text(aes(x=POS_X, y=POS_Y, label=TEXT), data=label_df, size=8, color=INK)
    + geom_text(aes(x=POS_X, y=POS_Y, label=TEXT), data=scale_df, size=6, color=INK_SOFT)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + coord_fixed(ratio=1)
    + labs(title="radar-basic · python · plotnine · anyplot.ai", fill=SERIES, color=SERIES)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, weight="bold", color=INK),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_margin=8,
        legend_key_width=24,
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
