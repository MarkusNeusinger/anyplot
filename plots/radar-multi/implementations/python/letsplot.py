""" anyplot.ai
radar-multi: Multi-Series Radar Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import math
import os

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
    scale_color_manual,
    scale_fill_manual,
    theme,
)


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_VALUES = [20, 40, 60, 80, 100]  # radial gridline values on the 0-100 score scale

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SCORE = "Score (0-100)"  # role: value
PRODUCT = "Product"  # role: series

# Data: replace this block with your own long table (one row per product and attribute)
df = pd.DataFrame(
    {
        PRODUCT: ["Model Aster"] * 6 + ["Model Borealis"] * 6 + ["Model Cinder"] * 6 + ["Model Delta"] * 6,
        ATTRIBUTE: ["Battery", "Camera", "Display", "Performance", "Storage", "Price Value"] * 4,
        SCORE: [85, 92, 90, 88, 75, 70, 75, 95, 88, 92, 70, 65, 80, 90, 82, 85, 65, 85, 90, 78, 85, 90, 80, 90],
    }
)

# Plot: reads only df and the constants above
categories = list(dict.fromkeys(df[ATTRIBUTE]))
n = len(categories)
products = list(dict.fromkeys(df[PRODUCT]))
r_max = max(GRID_VALUES)

# Product with the highest average score gets a subtle emphasis (focal point)
hero = df.groupby(PRODUCT, sort=False)[SCORE].mean().idxmax()

# Angles for each category (evenly spaced, starting from top, clockwise)
angles = [i * 2 * math.pi / n for i in range(n)]
angle_of = dict(zip(categories, angles, strict=True))


def to_xy(radius, angle):
    return radius * math.sin(angle), radius * math.cos(angle)


# Cartesian coordinates for each product, closed by repeating the first point
rows = []
for product_name, group in df.groupby(PRODUCT, sort=False):
    for cat, val in zip(group[ATTRIBUTE], group[SCORE], strict=True):
        x, y = to_xy(val, angle_of[cat])
        rows.append({"x": x, "y": y, PRODUCT: product_name, "closing": False})
    rows.append({**rows[-len(group)], "closing": True})
poly_df = pd.DataFrame(rows)

# Gridlines (circles at each grid value)
grid_angles = [i * 2 * math.pi / 72 for i in range(73)]
grid_df = pd.DataFrame(
    [
        {"x": to_xy(radius, a)[0], "y": to_xy(radius, a)[1], "radius": radius}
        for radius in GRID_VALUES
        for a in grid_angles
    ]
)

# Spokes (center to just past the outer ring)
spoke_rows = []
for i, a in enumerate(angles):
    x, y = to_xy(r_max * 1.05, a)
    spoke_rows += [{"x": 0, "y": 0, "group": i}, {"x": x, "y": y, "group": i}]
spoke_df = pd.DataFrame(spoke_rows)

# Category labels at the outer edge
label_df = pd.DataFrame(
    [{"label": cat, "x": to_xy(r_max * 1.25, a)[0], "y": to_xy(r_max * 1.25, a)[1]} for cat, a in angle_of.items()]
)

# Grid value labels in the gap between the last two spokes, clear of the polygons
gap_angle = (n // 2 + 0.5) * 2 * math.pi / n
value_label_df = pd.DataFrame(
    [{"label": str(v), "x": to_xy(v, gap_angle)[0], "y": to_xy(v, gap_angle)[1]} for v in GRID_VALUES]
)

# Build the plot
# Note: geom_line() connects points sorted by x, which turns a circular/radial
# path into a chaotic zigzag; geom_path() preserves the data's own point order,
# which is required for these polar-via-cartesian shapes.
plot = (
    ggplot()
    # Gridlines (concentric circles) - thin solid low-alpha rings
    + geom_path(aes(x="x", y="y", group="radius"), data=grid_df, color=INK_SOFT, size=0.4, alpha=0.15)
    # Spokes (radial lines)
    + geom_path(aes(x="x", y="y", group="group"), data=spoke_df, color=INK_SOFT, size=0.4, alpha=0.3)
    # Filled polygons for each series (lower alpha for overlapping series)
    + geom_polygon(aes(x="x", y="y", fill=PRODUCT, group=PRODUCT), data=poly_df, alpha=0.2)
    # Outlines in category order (not x-sorted)
    + geom_path(aes(x="x", y="y", color=PRODUCT, group=PRODUCT), data=poly_df, size=1.2)
    # Emphasize the top-scoring product as a focal point (thicker outline)
    + geom_path(
        aes(x="x", y="y", color=PRODUCT, group=PRODUCT),
        data=poly_df[poly_df[PRODUCT] == hero],
        size=2.2,
        show_legend=False,
    )
    # Points at each vertex (exclude the closing point to avoid a double dot)
    + geom_point(aes(x="x", y="y", color=PRODUCT), data=poly_df[~poly_df["closing"]], size=4)
    + scale_fill_manual(values=IMPRINT, limits=products)
    + scale_color_manual(values=IMPRINT, limits=products)
    + geom_text(aes(x="x", y="y", label="label"), data=label_df, size=5.5, color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=value_label_df, size=4.5, color=INK_SOFT)
    # Equal axes so the rings stay circles; span from the label ring plus a margin
    + coord_fixed(xlim=(-r_max * 1.45, r_max * 1.45), ylim=(-r_max * 1.45, r_max * 1.45))
    + labs(title="Smartphone Comparison · radar-multi · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        legend_title=element_text(size=13, color=INK),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="bottom",
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
    )
)

# Square canvas (600x600 @ scale=4 -> 2400x2400); the one-panel grid paints the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save outputs
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
