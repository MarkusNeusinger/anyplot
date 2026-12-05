"""anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-07
"""

import os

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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_MAX = 100  # the value scale runs 0 to 100
RING_STEP = 20  # gridline rings at regular value intervals

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SCORE = "Score (0-100)"  # role: value
PRODUCT = "Product"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
attributes = ["Price", "Quality", "Durability", "Support", "Features", "Design"]
scores = {
    "Summit Max": [85, 90, 75, 80, 70, 85],
    "Vertex Pro": [70, 75, 90, 65, 85, 70],
    "Nimbus X": [95, 60, 70, 90, 75, 60],
    "Orbit Lite": [60, 80, 85, 75, 90, 80],
}
df = pd.DataFrame(
    {
        ATTRIBUTE: attributes * len(scores),
        PRODUCT: [name for name in scores for _ in attributes],
        SCORE: [v for values in scores.values() for v in values],
    }
)

# Plot: reads only df and the constants above
products = df[PRODUCT].unique().tolist()
axes_names = df[ATTRIBUTE].unique().tolist()
n_axes = len(axes_names)
angle = {name: 2 * np.pi * i / n_axes for i, name in enumerate(axes_names)}


def to_xy(radius, theta):
    """Polar to cartesian, first axis at the top, going clockwise."""
    return radius * np.sin(theta), radius * np.cos(theta)


# Series polygons: close each one by repeating its first row
closed = pd.concat([pd.concat([g, g.iloc[:1]]) for _, g in df.groupby(PRODUCT, sort=False)], ignore_index=True)
closed["x"], closed["y"] = to_xy(closed[SCORE], closed[ATTRIBUTE].map(angle))
closed["order"] = closed.groupby(PRODUCT, sort=False).cumcount()
closed[PRODUCT] = pd.Categorical(closed[PRODUCT], categories=products)
vertices = closed[closed["order"] < n_axes]

# Gridline rings as closed paths
radii = np.arange(RING_STEP, SCALE_MAX + 1, RING_STEP)
theta = np.linspace(0, 2 * np.pi, 121)
rings = pd.DataFrame([(r, *to_xy(r, t)) for r in radii for t in theta], columns=["radius", "x", "y"])

# Spokes from the center to the outer ring
spokes = pd.DataFrame(
    [(name, *to_xy(r, angle[name])) for name in axes_names for r in (0, SCALE_MAX)], columns=["axis", "x", "y"]
)

# Axis labels at the outer end of each spoke
label_x, label_y = to_xy(SCALE_MAX * 1.17, np.array([angle[name] for name in axes_names]))
axis_labels = pd.DataFrame({"label": axes_names, "x": label_x, "y": label_y})

# Ring values, placed just left of the top spoke
ring_x, ring_y = to_xy(radii, 0)
ring_labels = pd.DataFrame({"label": radii.astype(str), "x": ring_x - SCALE_MAX * 0.07, "y": ring_y})

limit = SCALE_MAX * 1.32
title = "radar-multi · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="radius"), data=rings, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_path(aes(x="x", y="y", group="axis"), data=spokes, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_polygon(aes(x="x", y="y", fill=PRODUCT, group=PRODUCT), data=closed, alpha=0.2)
    + geom_path(aes(x="x", y="y", color=PRODUCT, group=PRODUCT), data=closed, size=1.0)
    + geom_point(aes(x="x", y="y", color=PRODUCT), data=vertices, size=2.5)
    + geom_text(aes(x="x", y="y", label="label"), data=axis_labels, size=11, color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=ring_labels, size=8, color=INK_SOFT, ha="right")
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=products)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=products)
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + coord_fixed()
    + guides(fill=guide_legend(nrow=1), color=guide_legend(nrow=1))
    + labs(title=title, fill=PRODUCT, color=PRODUCT)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
