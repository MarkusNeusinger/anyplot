""" anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per laptop in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SCORE = "Score"  # role: value
LAPTOP = "Laptop"  # role: series

# Data - reviewer scores (0-100) of four laptop models, one row per laptop and attribute
categories = ["Value for money", "Quality", "Durability", "Support", "Features", "Design"]

laptops = {
    "Halbren 14": [85, 90, 75, 80, 70, 85],
    "Drovik 16": [70, 75, 90, 65, 85, 70],
    "Nimbus 13": [95, 60, 70, 90, 75, 60],
    "Forge 15": [60, 80, 85, 75, 90, 80],
}

df = pd.DataFrame(
    [(cat, val, name) for name, values in laptops.items() for cat, val in zip(categories, values, strict=True)],
    columns=[ATTRIBUTE, SCORE, LAPTOP],
)

# Plot: reads only df and the constants above
attributes = df[ATTRIBUTE].unique().tolist()
laptop_order = df[LAPTOP].unique().tolist()
n = len(attributes)

# Spokes evenly spaced clockwise from the top; the outer ring is the next multiple of 20 above the data
angle_of = {attribute: i * 2 * math.pi / n for i, attribute in enumerate(attributes)}
r_max = math.ceil(df[SCORE].max() / 20) * 20
rings = np.arange(20, r_max + 1, 20)

# Polar to cartesian: angle 0 points up, angles grow clockwise
radar = df.assign(angle=df[ATTRIBUTE].map(angle_of))
radar["x"] = radar[SCORE] * np.sin(radar["angle"])
radar["y"] = radar[SCORE] * np.cos(radar["angle"])

# Gridline rings: closed circles, drawn in point order by geom_path
circle = np.linspace(0, 2 * math.pi, 181)
grid_df = pd.DataFrame([{"x": r * math.sin(a), "y": r * math.cos(a), "ring": r} for r in rings for a in circle])

# Spokes from the center to just past the outer ring, labels beyond their ends
spoke_df = pd.DataFrame({"angle": list(angle_of.values()), "label": attributes})
spoke_df["xend"] = 1.05 * r_max * np.sin(spoke_df["angle"])
spoke_df["yend"] = 1.05 * r_max * np.cos(spoke_df["angle"])
spoke_df["lx"] = 1.16 * r_max * np.sin(spoke_df["angle"])
spoke_df["ly"] = 1.16 * r_max * np.cos(spoke_df["angle"])

# Ring values along the bisector of the third and fourth spokes (Durability and Support), where no outline crosses a ring value
label_angle = 2.5 * 2 * math.pi / n
ring_df = pd.DataFrame({"r": rings, "label": [str(r) for r in rings]})
ring_df["x"] = ring_df["r"] * math.sin(label_angle)
ring_df["y"] = ring_df["r"] * math.cos(label_angle)

limit = 1.27 * r_max

plot = (
    ggplot(radar, aes(x="x", y="y"))
    + geom_path(aes(group="ring"), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_segment(aes(x=0, y=0, xend="xend", yend="yend"), data=spoke_df, color=INK_SOFT, size=0.4, alpha=0.35)
    # geom_polygon closes each series itself; the fill is translucent, the outline keeps full color
    + geom_polygon(aes(fill=LAPTOP, color=LAPTOP, group=LAPTOP), alpha=0.2, size=0.7)
    + geom_point(aes(color=LAPTOP), size=1.8)
    # Ring values on a page-colored chip so outlines crossing the bisector never cut through them
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=ring_df,
        size=8,
        color=INK_SOFT,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.15,
    )
    + geom_text(aes(x="lx", y="ly", label="label"), data=spoke_df, size=10, color=INK, fontweight="bold")
    + scale_fill_manual(values=IMPRINT, limits=laptop_order)
    + scale_color_manual(values=IMPRINT, limits=laptop_order)
    + guides(fill=guide_legend(nrow=1), color=guide_legend(nrow=1))
    + scale_x_continuous(limits=(-limit, limit), expand=(0, 0))
    + scale_y_continuous(limits=(-limit, limit), expand=(0, 0))
    + coord_fixed()
    + labs(title="radar-multi · python · plotnine · anyplot.ai", fill=LAPTOP, color=LAPTOP)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK, ha="center"),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

# Save: the 6 x 6 in figure at 400 dpi gives the square 2400 x 2400 canvas
plot.save(f"plot-{THEME}.png", dpi=400)
