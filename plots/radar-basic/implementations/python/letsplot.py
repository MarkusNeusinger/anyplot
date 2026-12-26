""" anyplot.ai
radar-basic: Basic Radar Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme-adaptive chrome (Imprint palette data colors stay constant across themes)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_MAX = 10  # the panel's rating scale runs from 0 to this value
RING_COUNT = 5  # regular gridline rings between the center and the outer ring
VALUE_LABEL_SLOT = (
    4.7  # ring values sit between the spokes with index 4 and 5, nearer the second, clear of both outlines
)

# Columns: set these to your table's column names
CATEGORY = "Attribute"  # role: category
VALUES = ["3 months", "18 months"]  # role: value
SERIES = "Age"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("cheese.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Milky", "Creamy", "Sweet", "Nutty", "Salty", "Pungent", "Crumbly"],
        "3 months": [7.2, 6.8, 3.1, 1.6, 3.4, 0.9, 1.2],
        "18 months": [2.1, 2.9, 4.4, 6.9, 6.0, 5.3, 7.5],
    }
)

# Plot: reads only df and the constants above
categories = list(df[CATEGORY])
SCORE = "Intensity"  # name of the melted value column
n = len(categories)

# Rings: regular steps up to the scale maximum, or a rounded-up data maximum on a larger scale
ring_max = max(SCALE_MAX, 2 * math.ceil(np.nanmax(df[VALUES].to_numpy()) / 2))
grid_values = [ring_max * k / RING_COUNT for k in range(1, RING_COUNT + 1)]

# Angle of each category (evenly spaced, first at the top, clockwise), in cartesian terms
angle_of = {cat: math.pi / 2 - i * 2 * math.pi / n for i, cat in enumerate(categories)}

# Long format: one row per category and series, with cartesian coordinates
long_df = df.melt(id_vars=CATEGORY, value_vars=VALUES, var_name=SERIES, value_name=SCORE)
long_df[SERIES] = pd.Categorical(long_df[SERIES], categories=VALUES)
long_df["angle"] = long_df[CATEGORY].map(angle_of)
long_df["x"] = long_df[SCORE] * np.cos(long_df["angle"])
long_df["y"] = long_df[SCORE] * np.sin(long_df["angle"])
long_df["order"] = long_df.groupby(SERIES, sort=False, observed=True).cumcount()

# Close each polygon by repeating its first point
closing = long_df[long_df["order"] == 0].copy()
closing["order"] = n
closed_df = pd.concat([long_df, closing]).sort_values("order", kind="stable").reset_index(drop=True)

# Gridlines: concentric circles
ring_angles = np.linspace(0, 2 * math.pi, 145)  # 144 segments per circle
grid_df = pd.DataFrame(
    [{"x": r * math.cos(a), "y": r * math.sin(a), "radius": r} for r in grid_values for a in ring_angles]
)

# Spokes: center to just past the outer ring
spoke_rows = []
for i, cat in enumerate(categories):
    spoke_rows.append({"x": 0, "y": 0, "group": i})
    spoke_rows.append(
        {"x": 1.05 * ring_max * math.cos(angle_of[cat]), "y": 1.05 * ring_max * math.sin(angle_of[cat]), "group": i}
    )
spoke_df = pd.DataFrame(spoke_rows)

# Category labels outside the outer ring
label_df = pd.DataFrame(
    [
        {"label": cat, "x": 1.2 * ring_max * math.cos(angle_of[cat]), "y": 1.2 * ring_max * math.sin(angle_of[cat])}
        for cat in categories
    ]
)

# Ring values on the angular bisector between two spokes (clockwise from the top)
value_label_angle = math.pi / 2 - VALUE_LABEL_SLOT * 2 * math.pi / n
value_label_df = pd.DataFrame(
    [
        {"label": f"{v:g}", "x": v * math.cos(value_label_angle), "y": v * math.sin(value_label_angle)}
        for v in grid_values
    ]
)

title = "radar-basic · python · letsplot · anyplot.ai"
subtitle = "One hard cheese at two ages, mean panel intensity from 0 to 10"
title_fontsize = round(16 * (60 / len(title) if len(title) > 60 else 1.0))
title_fontsize = max(title_fontsize, 11)

# Hover: the age over "Attribute: value"; the other layers open no tooltip
vertex_tooltips = layer_tooltips().title(f"@{{{SERIES}}}").line(f"@{{{CATEGORY}}}: @{{{SCORE}}}")

# Build the plot
plot = (
    ggplot()
    # Gridlines (concentric circles) - geom_path preserves point order (geom_line
    # sorts by x, which breaks a circle traced by angle into a star pattern)
    + geom_path(aes(x="x", y="y", group="radius"), data=grid_df, color=INK_SOFT, size=0.6, alpha=0.3, tooltips="none")
    # Spokes (radial lines)
    + geom_path(aes(x="x", y="y", group="group"), data=spoke_df, color=INK_SOFT, size=0.6, alpha=0.3, tooltips="none")
    # Filled polygons for each series
    + geom_polygon(aes(x="x", y="y", fill=SERIES, group=SERIES), data=closed_df, alpha=0.25, tooltips="none")
    # Ink-color outline behind each line, peeking out a touch on either side, so the
    # lower-contrast lavender series still reads clearly against the page background
    + geom_path(aes(x="x", y="y", group=SERIES), data=closed_df, color=INK, size=2.8, alpha=0.5, tooltips="none")
    # Lines connecting points, in category order (geom_path, not geom_line)
    + geom_path(aes(x="x", y="y", color=SERIES, group=SERIES), data=closed_df, size=2, tooltips="none")
    # Points at each vertex (exclude the closing point to avoid double dot) - shape 21
    # gives a filled marker with an ink-color border stroke for the same contrast boost
    + geom_point(
        aes(x="x", y="y", fill=SERIES), data=long_df, shape=21, color=INK, size=6, stroke=1.2, tooltips=vertex_tooltips
    )
    # Imprint palette - brand green first, lavender second
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_color_manual(values=IMPRINT_PALETTE)
    # Equal axes keep the rings true circles
    + coord_fixed(xlim=(-1.32 * ring_max, 1.32 * ring_max), ylim=(-1.32 * ring_max, 1.32 * ring_max))
    # Axis limits for square plot
    + scale_x_continuous(limits=(-1.32 * ring_max, 1.32 * ring_max))
    + scale_y_continuous(limits=(-1.32 * ring_max, 1.32 * ring_max))
    # Title and legend
    + labs(title=title, subtitle=subtitle, fill=SERIES, color=SERIES)
    # Square format for symmetric radar chart
    + ggsize(600, 600)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_fontsize, color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="bottom",
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
        panel_grid=element_blank(),
        panel_border=element_blank(),
    )
)

# Category labels (12 px) in theme-adaptive ink; geom_text size is about half the px size
plot = plot + geom_text(aes(x="x", y="y", label="label"), data=label_df, size=6, color=INK)

# Ring values (10 px) in soft ink
plot = plot + geom_text(aes(x="x", y="y", label="label"), data=value_label_df, size=5, color=INK_SOFT)

# Fixed-aspect panel: a one-panel grid paints the whole square canvas with the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save outputs (PNG scaled 4x to 2400x2400, plus interactive HTML)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
