""" anyplot.ai
donut-nested: Nested Donut Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import colorsys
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
    geom_pie,
    geom_text,
    gggrid,
    ggplot,
    ggsize,
    labs,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
LABEL_DARK = "#1A1A17"
LABEL_LIGHT = "#FAF8F1"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CHILD_MIX_STEP = 0.24  # share of white (or near-black on light hues) added per child rank
MAX_CHILD_MIX = 0.6  # largest share, so the lightest child still reads against the page

LEVEL_1 = "level_1"  # role: level_1
LEVEL_2 = "level_2"  # role: level_2
VALUE = "value"  # role: value

# Data - budget allocation by department (inner ring) and expense category (outer ring)
df = pd.DataFrame(
    {
        LEVEL_1: ["Marketing"] * 3 + ["Operations"] * 3 + ["R&D"] * 2 + ["Sales"] * 2,
        LEVEL_2: [
            "Advertising",
            "Events",
            "Content",
            "Facilities",
            "IT Support",
            "Logistics",
            "Product Dev",
            "Research",
            "Field Sales",
            "Inside Sales",
        ],
        VALUE: [18, 8, 6, 12, 10, 8, 15, 10, 9, 4],
    }
)

# Plot
total_value = df[VALUE].sum()
parents = list(dict.fromkeys(df[LEVEL_1]))
children = list(df[LEVEL_2])

# Both rings share one fill scale, so both columns are cast to the same ordered
# categorical (parents first, then children grouped by parent).
all_categories = list(dict.fromkeys(parents + children))

# Inner ring: one wedge per parent, in order of first appearance.
inner_df = df.groupby(LEVEL_1, as_index=False, sort=False)[VALUE].sum()
# Outer ring: children, grouped parent-by-parent so wedge boundaries line up with the inner ring.
outer_df = df.copy()

# Color families: each parent takes an Imprint hue; its children step in lightness by value rank,
# lighter for dark hues and darker for hues already light, so every child stays distinct.
parent_color = {parent: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, parent in enumerate(parents)}
child_color = {}
for parent in parents:
    channels = [int(parent_color[parent][i : i + 2], 16) for i in (1, 3, 5)]
    base_lightness = colorsys.rgb_to_hls(*(c / 255 for c in channels))[1]
    target = (26, 26, 23) if base_lightness > 0.65 else (255, 255, 255)
    ranked = df[df[LEVEL_1] == parent].sort_values(VALUE, ascending=False)
    for rank, child in enumerate(ranked[LEVEL_2]):
        share = min(MAX_CHILD_MIX, rank * CHILD_MIX_STEP)
        mixed = [round(c * (1 - share) + t * share) for c, t in zip(channels, target, strict=True)]
        child_color[child] = f"#{mixed[0]:02X}{mixed[1]:02X}{mixed[2]:02X}"
color_by_name = {**child_color, **parent_color}
all_colors = [color_by_name[name] for name in all_categories]

# Label ink per wedge: whichever of the two page inks has the higher contrast on the fill.
label_ink = {}
for name, fill in {**parent_color, **child_color}.items():
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    contrast_dark = (luminance + 0.05) / 0.0605  # against #1A1A17
    contrast_light = 0.98 / (luminance + 0.05)  # against #FAF8F1
    label_ink[name] = LABEL_DARK if contrast_dark >= contrast_light else LABEL_LIGHT

inner_df[LEVEL_1] = pd.Categorical(inner_df[LEVEL_1], categories=all_categories, ordered=True)
outer_df[LEVEL_2] = pd.Categorical(outer_df[LEVEL_2], categories=all_categories, ordered=True)

# Ring geometry (data units), with a gap between rings.
r_inner_1, r_outer_1 = 20, 38
r_inner_2, r_outer_2 = 41, 64
limit = r_outer_2 + 3
label_r_inner = r_inner_1 + (r_outer_1 - r_inner_1) * 0.6
label_r_outer = (r_inner_2 + r_outer_2) / 2

# Mid-angle of every wedge (start at 12 o'clock, clockwise) for label placement.
for ring, radius, column in ((inner_df, label_r_inner, LEVEL_1), (outer_df, label_r_outer, LEVEL_2)):
    share = ring[VALUE] / total_value
    mid_angle = math.pi / 2 - (share.cumsum() - share / 2) * 2 * math.pi
    ring["x"], ring["y"] = 0.0, 0.0
    ring["label_x"] = radius * mid_angle.apply(math.cos)
    ring["label_y"] = radius * mid_angle.apply(math.sin)
    ring["ink"] = ring[column].astype(str).map(label_ink)

# geom_text size is in mm; convert the intended pt sizes
MM_PER_PT = 1 / 2.845

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    plot_title=element_text(size=16, color=INK, hjust=0.5),
    axis_title=element_blank(),
    axis_text=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    panel_grid=element_blank(),
    legend_position="none",
)

plot = (
    ggplot()
    + geom_pie(
        aes(x="x", y="y", slice=VALUE, fill=LEVEL_1),
        data=inner_df,
        stat="identity",
        size=2 * r_outer_1,
        size_unit="x",
        hole=r_inner_1 / r_outer_1,
        start=0,
        direction=1,
        color=PAGE_BG,
        spacer_color=PAGE_BG,
        stroke=3,
    )
    + geom_pie(
        aes(x="x", y="y", slice=VALUE, fill=LEVEL_2),
        data=outer_df,
        stat="identity",
        size=2 * r_outer_2,
        size_unit="x",
        hole=r_inner_2 / r_outer_2,
        start=0,
        direction=1,
        color=PAGE_BG,
        spacer_color=PAGE_BG,
        stroke=3,
    )
    + geom_text(
        aes(x="label_x", y="label_y", label=LEVEL_1, color="ink"), data=inner_df, size=13 * MM_PER_PT, fontface="bold"
    )
    + geom_text(aes(x="label_x", y="label_y", label=LEVEL_2, color="ink"), data=outer_df, size=11 * MM_PER_PT)
    + geom_text(x=0, y=0, label=f"Total\n${total_value}M", size=20 * MM_PER_PT, color=INK, fontface="bold")
    + scale_fill_manual(values=all_colors)
    + scale_color_identity()
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-limit, limit))
    + scale_y_continuous(limits=(-limit, limit))
    + labs(title="donut-nested · python · letsplot · anyplot.ai")
    + anyplot_theme
)

# Fixed aspect: the one-panel grid paints the whole square canvas in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
