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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RING_STEP = 20  # value distance between gridline rings

# Columns: set these to your table's column names
CATEGORY = "Attribute"  # role: category
VALUE = "Score (0-100)"  # role: value
SERIES = "Product"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Price", "Quality", "Durability", "Support", "Features", "Design"] * 4,
        SERIES: ["Product A"] * 6 + ["Product B"] * 6 + ["Product C"] * 6 + ["Product D"] * 6,
        VALUE: [85, 90, 75, 80, 70, 85, 70, 75, 90, 65, 85, 70, 95, 60, 70, 90, 75, 60, 60, 80, 85, 75, 90, 80],
    }
)

# Plot: reads only df and the constants above
categories = df[CATEGORY].unique().tolist()
series_names = df[SERIES].unique().tolist()
n_axes = len(categories)
top = np.ceil(df[VALUE].max() / RING_STEP) * RING_STEP
angle = {cat: 2 * np.pi * i / n_axes for i, cat in enumerate(categories)}


def to_xy(radius, theta):
    """Cartesian position of a radius on the spoke at angle theta, spoke 0 pointing up."""
    return radius * np.sin(theta), radius * np.cos(theta)


# Polygons: rows in axis order, the first row repeated at the end to close each outline
rows = pd.concat([pd.concat([g, g.iloc[[0]]]) for _, g in df.groupby(SERIES, sort=False)], ignore_index=True)
rows["x"], rows["y"] = to_xy(rows[VALUE], rows[CATEGORY].map(angle))
vertices = rows.groupby(SERIES, sort=False).head(n_axes)

# Gridline rings as closed polygons through the spokes
ring_rows = []
for radius in np.arange(RING_STEP, top + 1, RING_STEP):
    for k in range(n_axes + 1):
        x, y = to_xy(radius, 2 * np.pi * (k % n_axes) / n_axes)
        ring_rows.append({"x": x, "y": y, "ring": radius})
rings = pd.DataFrame(ring_rows)

# Spokes from the center to the outer ring
spokes = pd.DataFrame(
    [{"x": x, "y": y, "spoke": cat} for cat in categories for x, y in [(0.0, 0.0), to_xy(top, angle[cat])]]
)

# Axis labels at the outer end of each spoke, ring values along the first spoke
label_x, label_y = to_xy(top * 1.16, np.array([angle[cat] for cat in categories]))
axis_labels = pd.DataFrame({"label": categories, "x": label_x, "y": label_y})
ring_values = pd.DataFrame({"label": [f"{r:g}" for r in sorted(rings["ring"].unique())], "x": 5.0})
ring_values["y"] = sorted(rings["ring"].unique())

plot = (
    ggplot()
    + geom_path(aes(x="x", y="y", group="ring"), data=rings, color=INK_SOFT, size=0.4, alpha=0.35, linetype="dashed")
    + geom_path(aes(x="x", y="y", group="spoke"), data=spokes, color=INK_SOFT, size=0.4, alpha=0.35)
    + geom_polygon(aes(x="x", y="y", fill=SERIES, group=SERIES), data=rows, alpha=0.2, size=0)
    + geom_path(aes(x="x", y="y", color=SERIES, group=SERIES), data=rows, size=1.3)
    + geom_point(aes(x="x", y="y", color=SERIES), data=vertices, size=3.5)
    + geom_text(aes(x="x", y="y", label="label"), data=axis_labels, size=11, color=INK)
    + geom_text(
        aes(x="x", y="y", label="label"), data=ring_values, size=8, color=INK_SOFT, ha="left", va="bottom", nudge_y=1
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=series_names)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=series_names)
    + scale_x_continuous(limits=(-top * 1.3, top * 1.3))
    + scale_y_continuous(limits=(-top * 1.25, top * 1.25))
    + coord_fixed()
    + labs(title="radar-multi · python · plotnine · anyplot.ai", fill=SERIES, color=SERIES)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=14, color=INK),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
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
