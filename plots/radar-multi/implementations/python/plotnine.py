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
    geom_label,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    guides,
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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RING_STEP = 20  # value interval between gridline rings

# Columns: set these to your table's column names
CATEGORY = "Attribute"  # role: category
VALUE = "Score (0-100)"  # role: value
SERIES = "Product"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Price", "Quality", "Durability", "Support", "Features", "Design"] * 4,
        SERIES: ["Nimbus X"] * 6 + ["Vertex Pro"] * 6 + ["Orbit Lite"] * 6 + ["Summit Max"] * 6,
        VALUE: [85, 90, 75, 80, 70, 85, 70, 75, 90, 65, 85, 70, 95, 60, 70, 90, 75, 60, 60, 80, 85, 75, 90, 80],
    }
)

# Plot: reads only df and the constants above
categories = df[CATEGORY].unique().tolist()
series_names = df[SERIES].unique().tolist()
n_axes = len(categories)
outer = int(np.ceil(df[VALUE].max() / RING_STEP)) * RING_STEP


def to_xy(radius, axis_index):
    """Cartesian position of a value on a spoke; the first spoke points up, spokes run clockwise."""
    theta = 2 * np.pi * np.asarray(axis_index, dtype=float) / n_axes
    return radius * np.sin(theta), radius * np.cos(theta)


# Polygons: each series joined in spoke order, closed by repeating its first row
poly = df.assign(axis_index=df[CATEGORY].map({c: i for i, c in enumerate(categories)}))
poly[SERIES] = pd.Categorical(poly[SERIES], categories=series_names, ordered=True)
poly = poly.sort_values([SERIES, "axis_index"])
closing = poly.groupby(SERIES, observed=True).head(1).assign(axis_index=n_axes)
poly = pd.concat([poly, closing]).sort_values([SERIES, "axis_index"])
poly["x"], poly["y"] = to_xy(poly[VALUE], poly["axis_index"])

# Gridline rings, labelled at the middle of the gap between the first two spokes
ring_values = np.arange(RING_STEP, outer + 1, RING_STEP)
ring_angles = np.linspace(0, n_axes, 181)
rings = pd.DataFrame([(v, *to_xy(v, a)) for v in ring_values for a in ring_angles], columns=["ring", "x", "y"])
ring_labels = pd.DataFrame({"label": ring_values.astype(str)})
ring_labels["x"], ring_labels["y"] = to_xy(ring_values, 0.5)

# Spokes and the category labels at their outer ends
spokes = pd.DataFrame({"spoke": np.repeat(np.arange(n_axes), 2), "r": np.tile([0, outer], n_axes)})
spokes["x"], spokes["y"] = to_xy(spokes["r"], np.repeat(np.arange(n_axes), 2))
axis_labels = pd.DataFrame({"label": categories})
axis_labels["x"], axis_labels["y"] = to_xy(outer * 1.14, np.arange(n_axes))

limit = outer * 1.3
plot = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="ring"), data=rings, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_path(aes(x="x", y="y", group="spoke"), data=spokes, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_polygon(aes(x="x", y="y", fill=SERIES, group=SERIES), data=poly, alpha=0.2)
    + geom_path(aes(x="x", y="y", color=SERIES, group=SERIES), data=poly, size=1.2)
    + geom_point(aes(x="x", y="y", color=SERIES), data=poly[poly["axis_index"] < n_axes], size=3.5)
    + geom_label(
        aes(x="x", y="y", label="label"),
        data=ring_labels,
        size=7,
        color=INK_SOFT,
        fill=PAGE_BG,
        alpha=0.9,
        label_size=0,
        label_padding=0.12,
    )
    + geom_text(aes(x="x", y="y", label="label"), data=axis_labels, size=11, color=INK)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=series_names)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=series_names)
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + coord_fixed(ratio=1)
    + guides(fill="none")
    + labs(title="radar-multi · python · plotnine · anyplot.ai", color=SERIES)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=14, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
