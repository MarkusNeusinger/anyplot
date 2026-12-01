"""anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_linerange,
    geom_point,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
UNCONFORMITY_RED = "#AE3030"  # Imprint matte red, reserved for the unconformity
COL_WIDTH = 3.5  # schematic column width, in plot units
# One pattern per lithology, assigned in order of first appearance and cycled
STIPPLE, DASHES, BRICK, RANDOM, CLASTS, FINE = range(6)
PATTERNS = [STIPPLE, DASHES, BRICK, RANDOM, CLASTS, FINE]

# Columns: set these to your table's column names
TOP = "top"  # role: top
BOTTOM = "bottom"  # role: bottom
LITHOLOGY = "lithology"  # role: lithology
FORMATION = "formation"  # role: formation
AGE = "age"  # role: age

# Data: replace this block with your own table, for example df = pd.read_csv("section.csv")
df = pd.DataFrame(
    {
        TOP: [0, 12, 28, 45, 58, 72, 95, 115, 138, 160],
        BOTTOM: [12, 28, 45, 58, 72, 95, 115, 138, 160, 180],
        LITHOLOGY: [
            "Sandstone",
            "Shale",
            "Limestone",
            "Siltstone",
            "Sandstone",
            "Conglomerate",
            "Shale",
            "Limestone",
            "Mudstone",
            "Sandstone",
        ],
        FORMATION: [
            "Frontier Fm",
            "Frontier Fm",
            "Madison Fm",
            "Madison Fm",
            "Kootenai Fm",
            "Kootenai Fm",
            "Morrison Fm",
            "Morrison Fm",
            "Sundance Fm",
            "Sundance Fm",
        ],
        AGE: [
            "Late Cretaceous",
            "Late Cretaceous",
            "Early Cretaceous",
            "Early Cretaceous",
            "Late Jurassic",
            "Late Jurassic",
            "Middle Jurassic",
            "Middle Jurassic",
            "Triassic",
            "Triassic",
        ],
    }
)

# Plot: reads only df and the constants above
layers = df.copy()
layers["mid"] = (layers[TOP] + layers[BOTTOM]) / 2
layers["thickness"] = layers[BOTTOM] - layers[TOP]
col_left = 0.0
col_right = COL_WIDTH
layers["x_center"] = (col_left + col_right) / 2

# Lithology fills in order of first appearance; matte red is skipped (unconformity only)
lith_names = layers[LITHOLOGY].unique().tolist()
fill_palette = [c for c in IMPRINT_PALETTE if c != UNCONFORMITY_RED]
lith_colors = {lith: fill_palette[i % len(fill_palette)] for i, lith in enumerate(lith_names)}
layers["width"] = col_right - col_left

# Unconformity: the age change directly below the thickest layer (first on ties), if any
age_change = layers[AGE] != layers[AGE].shift(-1)
age_change.iloc[-1] = False
unconformity_depth = None
if age_change.any():
    unconformity_depth = float(layers.loc[layers.loc[age_change, "thickness"].idxmax(), BOTTOM])

# FGDC/USGS-style pattern overlays, generated per layer
np.random.seed(42)
dot_rows = []
circle_rows = []
seg_rows = []

for _, row in layers.iterrows():
    top_val, bot_val = row[TOP], row[BOTTOM]
    thickness = bot_val - top_val
    if pd.isna(thickness):
        continue
    pattern = PATTERNS[lith_names.index(row[LITHOLOGY]) % len(PATTERNS)]

    if pattern == STIPPLE:
        n = int(thickness * 5)
        xs = np.random.uniform(col_left + 0.3, col_right - 0.3, n)
        ys = np.random.uniform(top_val + 0.5, bot_val - 0.5, n)
        for px, py in zip(xs, ys, strict=True):
            dot_rows.append({"x": px, "y": py})

    elif pattern == DASHES:
        y_pos = top_val + 1.0
        while y_pos < bot_val - 0.3:
            for x_start in np.arange(col_left + 0.3, col_right - 0.3, 0.8):
                seg_rows.append({"x": x_start, "y": y_pos, "xend": x_start + 0.45, "yend": y_pos})
            y_pos += 2.5

    elif pattern == BRICK:
        y_pos = top_val + 2.0
        ridx = 0
        while y_pos < bot_val - 1.0:
            seg_rows.append({"x": col_left + 0.2, "y": y_pos, "xend": col_right - 0.2, "yend": y_pos})
            offset = 0.8 if ridx % 2 == 0 else 0.0
            for vx in np.arange(col_left + 0.4 + offset, col_right - 0.3, 1.6):
                seg_rows.append({"x": vx, "y": max(y_pos - 4.0, top_val + 0.2), "xend": vx, "yend": y_pos})
            y_pos += 4.0
            ridx += 1

    elif pattern == RANDOM:
        n = int(thickness * 8)
        xs = np.random.uniform(col_left + 0.3, col_right - 0.3, n)
        ys = np.random.uniform(top_val + 0.5, bot_val - 0.5, n)
        dxs = np.random.uniform(-0.18, 0.18, n)
        for px, py, dx in zip(xs, ys, dxs, strict=True):
            seg_rows.append({"x": px, "y": py, "xend": px + dx, "yend": py + 0.3})

    elif pattern == CLASTS:
        n = int(thickness * 2.5)
        xs = np.random.uniform(col_left + 0.5, col_right - 0.5, n)
        ys = np.random.uniform(top_val + 1.0, bot_val - 1.0, n)
        for px, py in zip(xs, ys, strict=True):
            circle_rows.append({"x": px, "y": py})

    elif pattern == FINE:
        y_pos = top_val + 0.7
        while y_pos < bot_val - 0.3:
            for x_start in np.arange(col_left + 0.3, col_right - 0.3, 0.5):
                seg_rows.append({"x": x_start, "y": y_pos, "xend": x_start + 0.22, "yend": y_pos})
            y_pos += 1.8

dots_df = pd.DataFrame(dot_rows, columns=["x", "y"])
circles_df = pd.DataFrame(circle_rows, columns=["x", "y"])
lines_df = pd.DataFrame(seg_rows, columns=["x", "y", "xend", "yend"])

# Formation labels (one per formation, at its midpoint) on the right flank
form_groups = layers.groupby(FORMATION, sort=False).agg({TOP: "min", BOTTOM: "max"}).reset_index()
form_groups["mid"] = (form_groups[TOP] + form_groups[BOTTOM]) / 2
form_groups["x"] = col_right + 0.3

# Age labels (one per age, at its midpoint) on the left flank with bracket lines
age_groups = layers.groupby(AGE, sort=False).agg({TOP: "min", BOTTOM: "max"}).reset_index()
age_groups["mid"] = (age_groups[TOP] + age_groups[BOTTOM]) / 2
age_groups["x"] = col_left - 0.55
age_groups["ymin"] = age_groups[TOP] + 0.6
age_groups["ymax"] = age_groups[BOTTOM] - 0.6
age_groups["bracket_x"] = col_left - 0.25

# Layer boundary lines
boundaries = sorted(set(layers[TOP].tolist() + layers[BOTTOM].tolist()))
boundary_df = pd.DataFrame(
    {"x": [col_left] * len(boundaries), "xend": [col_right] * len(boundaries), "y": boundaries, "yend": boundaries}
)

# Unconformity wavy line
wavy_x = np.linspace(col_left - 0.15, col_right + 0.15, 60)
wavy_depths = [] if unconformity_depth is None else [unconformity_depth]
wavy_df = pd.concat(
    [
        pd.DataFrame(
            {
                "x": wavy_x[:-1],
                "y": d + np.sin(wavy_x[:-1] * 8) * 0.8,
                "xend": wavy_x[1:],
                "yend": d + np.sin(wavy_x[1:] * 8) * 0.8,
            }
        )
        for d in wavy_depths
    ]
    or [pd.DataFrame(columns=["x", "y", "xend", "yend"], dtype=float)],
    ignore_index=True,
)
unconf_label_df = pd.DataFrame(
    {"x": [col_right + 0.3] * len(wavy_depths), "y": wavy_depths, "label": ["Unconformity"] * len(wavy_depths)}
)

# Axis extents: room for age labels on the left and formation labels on the right
x_min, x_max = col_left - 3.6, col_right + 3.7
depth_min, depth_max = layers[TOP].min(), layers[BOTTOM].max()

# Build plot using plotnine grammar of graphics
plot = (
    ggplot()
    # Layer fills - grammar-driven aesthetic mapping
    + geom_tile(
        data=layers,
        mapping=aes(x="x_center", y="mid", width="width", height="thickness", fill=LITHOLOGY),
        color=INK,
        size=0.7,
        alpha=0.62,
    )
    # Pattern overlays - line segments (dashes, brick, siltstone, mudstone)
    + geom_segment(data=lines_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK, size=0.45, alpha=0.85)
    # Pattern overlays - stipple dots (sandstone)
    + geom_point(data=dots_df, mapping=aes(x="x", y="y"), color=INK, size=0.9, alpha=0.8)
    # Pattern overlays - open clasts (conglomerate)
    + geom_point(
        data=circles_df, mapping=aes(x="x", y="y"), color=INK, size=2.6, alpha=0.7, shape="o", fill="none", stroke=0.8
    )
    # Layer boundary lines
    + geom_segment(data=boundary_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK, size=0.7)
    # Unconformity wavy line - Imprint matte red (#AE3030), the storytelling focal point
    + geom_segment(
        data=wavy_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color="#AE3030", size=1.8, alpha=0.95
    )
    + geom_text(
        data=unconf_label_df,
        mapping=aes(x="x", y="y", label="label"),
        ha="left",
        size=4.2,
        color="#AE3030",
        fontstyle="italic",
        fontweight="bold",
    )
    # Age bracket lines (idiomatic plotnine vertical ranges)
    + geom_linerange(data=age_groups, mapping=aes(x="bracket_x", ymin="ymin", ymax="ymax"), color=INK_SOFT, size=0.8)
    # Formation labels (plotnine-native styled text with elevated background)
    + geom_label(
        data=form_groups,
        mapping=aes(x="x", y="mid", label=FORMATION),
        ha="left",
        size=3.7,
        fontstyle="italic",
        color=INK,
        fill=ELEVATED_BG,
        label_padding=0.28,
        label_size=0.3,
    )
    # Age labels on the left flank
    + geom_text(
        data=age_groups, mapping=aes(x="x", y="mid", label=AGE), ha="right", size=3.6, fontweight="bold", color=INK_SOFT
    )
    # Scales - grammar-driven fill mapping
    + scale_fill_manual(values=lith_colors, name="Lithology")
    + scale_x_continuous(limits=(x_min, x_max), breaks=[])
    + scale_y_continuous(trans="reverse", name="Depth (m)", breaks=list(range(0, int(depth_max) + 20, 20)))
    + coord_cartesian(xlim=(x_min, x_max), ylim=(depth_max + 5, depth_min - 5))
    + labs(title="column-stratigraphic · python · plotnine · anyplot.ai", x="")
    + guides(fill=guide_legend(nrow=2))
    # Theme - theme-adaptive chrome over a 2400×2400 square canvas
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, face="bold", ha="center", color=INK),
        axis_title_y=element_text(size=11, color=INK),
        axis_title_x=element_blank(),
        axis_text_y=element_text(size=9, color=INK_SOFT),
        axis_text_x=element_blank(),
        axis_ticks_major_x=element_blank(),
        legend_title=element_text(size=11, face="bold", color=INK),
        legend_text=element_text(size=9, color=INK_SOFT),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_key_size=16,
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_margin=8,
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_minor_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

# Save (square 2400×2400)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
