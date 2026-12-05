"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _HERE]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    geom_label,
    geom_polygon,
    geom_text,
    ggplot,
    scale_color_identity,
    scale_fill_identity,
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: positions 1-3 colour the three circles
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RADIUS = 1.5  # circle radius in plot units; the three circles are equally sized
CENTER_GAP = 1.7  # distance between neighbouring circle centers (equilateral triangle)
ROW_GAP = 0.4  # vertical gap between stacked item labels of one zone
HALF_SPAN = 3.5  # the square plot area spans -HALF_SPAN..HALF_SPAN on both axes
# Symmetric three-circle layout: centers form an equilateral triangle
CENTERS = np.array([[-CENTER_GAP / 2, 0.5], [CENTER_GAP / 2, 0.5], [0.0, 0.5 - CENTER_GAP * np.sqrt(3) / 2]])

# Columns: set these to your table's column names
ITEM = "item"  # role: item
CIRCLE_A = "Peak Instagram"  # role: circle_a
CIRCLE_B = "Actually Nutritious"  # role: circle_b
CIRCLE_C = "Surprisingly Addictive"  # role: circle_c

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
# One row per item; each circle column says whether the item belongs to that circle.
memberships = {
    "Cloud Bread": (1, 0, 0),
    "Charcoal Ice Cream": (1, 0, 0),
    "Butterfly Pea Tea": (1, 0, 0),
    "Sardines": (0, 1, 0),
    "Kimchi": (0, 1, 0),
    "Lentil Soup": (0, 1, 0),
    "Takis": (0, 0, 1),
    "Boba Tea": (0, 0, 1),
    "Funyuns": (0, 0, 1),
    "Avocado Toast": (1, 1, 0),
    "Overnight Oats": (1, 1, 0),
    "Cronuts": (1, 0, 1),
    "Dirty Soda": (1, 0, 1),
    "Greek Yogurt": (0, 1, 1),
    "Edamame": (0, 1, 1),
    "Sourdough": (1, 1, 1),
    "Matcha": (1, 1, 1),
}
df = pd.DataFrame(
    [(item, *map(bool, flags)) for item, flags in memberships.items()], columns=[ITEM, CIRCLE_A, CIRCLE_B, CIRCLE_C]
)

# Plot: reads only df and the constants above
circle_names = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
centers = CENTERS[: len(circle_names)]
colors = IMPRINT_PALETTE[: len(circle_names)]

theta = np.linspace(0, 2 * np.pi, 240)
circles_df = pd.concat(
    [
        pd.DataFrame(
            {"circle": name, "x": cx + RADIUS * np.cos(theta), "y": cy + RADIUS * np.sin(theta), "fill": color}
        )
        for name, (cx, cy), color in zip(circle_names, centers, colors, strict=False)
    ],
    ignore_index=True,
)

# Item anchors: a zone's anchor is the mean of its circle centers, pushed away from the
# circles that are not in the zone (single zones: away from the diagram's center)
centroid = centers.mean(axis=0)


def zone_anchor(members):
    inside = centers[members].mean(axis=0)
    if len(members) == len(circle_names):
        return inside
    others = [i for i in range(len(circle_names)) if i not in members]
    away = inside - (centers[others].mean(axis=0) if len(members) > 1 else centroid)
    # pairwise lenses in the lower half are pushed further out, where they are wide enough for the label boxes
    pull = (0.65 if inside[1] > centroid[1] else 0.78) if len(members) > 1 else 1.2
    return inside + 0.45 * RADIUS * away / np.linalg.norm(away) * pull


# An item's zone is the tuple of circle indices it belongs to; items in no circle are not placed
items_df = df[[ITEM]].copy()
items_df["zone"] = [
    tuple(i for i, name in enumerate(circle_names) if pd.notna(r[name]) and r[name]) for _, r in df.iterrows()
]
items_df = items_df[items_df["zone"].map(len) > 0].reset_index(drop=True)
anchors = {zone: zone_anchor(list(zone)) for zone in items_df["zone"].unique()}
row = items_df.groupby("zone", sort=False).cumcount()
size = items_df.groupby("zone", sort=False)[ITEM].transform("count")
items_df["x"] = items_df["zone"].map(lambda z: anchors[z][0])
items_df["y"] = items_df["zone"].map(lambda z: anchors[z][1]) + ((size - 1) / 2 - row) * ROW_GAP

# Category names sit outside each circle, on its outer side (above for the upper circles, below for the lower)
above = centers[: len(circle_names), 1] > centroid[1]
cat_df = pd.DataFrame(
    {
        "label": circle_names,
        "x": centers[: len(circle_names), 0] * 2.1,
        "y": centers[: len(circle_names), 1] + np.where(above, RADIUS + 0.32, -(RADIUS + 0.35)),
        "color": colors,
    }
)

# Editorial title and spec subtitle
title_df = pd.DataFrame({"label": ["Food Trend Taxonomy"], "x": [0.0], "y": [HALF_SPAN - 0.28], "color": [INK]})
subtitle_df = pd.DataFrame(
    {
        "label": ["venn-labeled-items · python · plotnine · anyplot.ai"],
        "x": [0.0],
        "y": [HALF_SPAN - 0.68],
        "color": [INK_MUTED],
    }
)

plot = (
    ggplot()
    + geom_polygon(
        data=circles_df, mapping=aes(x="x", y="y", group="circle", fill="fill"), color=INK_SOFT, alpha=0.22, size=0.6
    )
    # geom_label gives each item a clean background box, more readable in overlapping zones
    + geom_label(
        data=items_df,
        mapping=aes(x="x", y="y", label=ITEM),
        size=8,
        color=INK,
        fill=ELEVATED_BG,
        label_size=0,
        label_padding=0.08,
        family="serif",
    )
    + geom_text(
        data=cat_df,
        mapping=aes(x="x", y="y", label="label", color="color"),
        size=18,
        fontweight="bold",
        family="serif",
        ha="center",
    )
    + geom_text(
        data=title_df,
        mapping=aes(x="x", y="y", label="label", color="color"),
        size=26,
        fontweight="bold",
        fontstyle="italic",
        family="serif",
    )
    + geom_text(data=subtitle_df, mapping=aes(x="x", y="y", label="label", color="color"), size=14, family="serif")
    + scale_fill_identity()
    + scale_color_identity()
    + scale_x_continuous(limits=(-HALF_SPAN, HALF_SPAN), expand=(0, 0))
    + scale_y_continuous(limits=(-HALF_SPAN, HALF_SPAN), expand=(0, 0))
    + coord_fixed(ratio=1)
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        legend_position="none",
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
