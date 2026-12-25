""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_identity,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: pie slices in canonical order, the merged slice takes the next position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 4  # how many of the smallest categories move from the pie into the bar
MAX_PIE = 5  # a longer table moves more categories into the bar, so the pie keeps at most this many
MERGED_NAME = "Other"
RADIUS = 1.0
EXPLODE = 0.07  # the merged slice is pulled out a little toward the bar
BAR_GAP = 0.75  # distance from the pie's rim to the bar's near side
BAR_WIDTH = 0.7
MIN_INSIDE_DEG = 26  # a pie slice narrower than this carries its label outside the rim
MIN_INSIDE_SHARE = 0.12  # a segment below this share of the bar's height labels to its right


def hex_mix(color, target, t):
    """Blend a hex color toward a target hex by the fraction t."""
    a = [int(color[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(target[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b, strict=True))


def luminance(color):
    """WCAG relative luminance of a hex color."""
    c = np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def label_ink(fill):
    """The theme ink with the higher contrast against the fill."""
    lum = luminance(fill)
    dark = (lum + 0.05) / (luminance(DARK_INK) + 0.05)
    light = (luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
    return DARK_INK if dark >= light else LIGHT_INK


# Columns: set these to your table's column names
CATEGORY = "Spending category"  # role: category
VALUE = "Visitor spending (million EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("spending.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Accommodation",
            "Food & dining",
            "Transport",
            "Shopping",
            "Guided tours",
            "Attractions",
            "Wellness & spa",
            "Nightlife",
        ],
        VALUE: [61.8, 35.2, 22.4, 11.9, 6.9, 5.6, 3.9, 2.5],
    }
)

# Plot: reads only df and the constants above
parts = df.dropna(subset=[VALUE]).sort_values(VALUE, ascending=False, kind="stable").reset_index(drop=True)
total = parts[VALUE].sum()
n_bar = max(1, min(max(N_BAR, len(parts) - MAX_PIE), len(parts) - 1))
cutoff = parts[VALUE].iloc[len(parts) - n_bar]  # a tie with the last moved category moves too
in_bar = parts[VALUE] <= cutoff
pie = parts[~in_bar]
bar = parts[in_bar]
other = bar[VALUE].sum()
merged_color = IMPRINT_PALETTE[len(pie)]

# Pie geometry: the merged slice is centred on the direction to the bar (0°), the others follow clockwise
span = 2 * np.pi * other / total
slices = [(MERGED_NAME, other, span / 2, -span / 2, merged_color, EXPLODE)]
start = -span / 2
for i, (name, value) in enumerate(zip(pie[CATEGORY], pie[VALUE], strict=True)):
    sweep = 2 * np.pi * value / total
    slices.append((name, value, start, start - sweep, IMPRINT_PALETTE[i], 0.0))
    start -= sweep

poly_rows = []
text_rows = []
leader_rows = []
for k, (name, value, a0, a1, color, shift) in enumerate(slices):
    steps = max(4, int(abs(a0 - a1) / (np.pi / 180)))
    angles = np.linspace(a0, a1, steps)
    xs = np.concatenate([[shift], shift + RADIUS * np.cos(angles)])
    ys = np.concatenate([[0.0], RADIUS * np.sin(angles)])
    share = 100 * value / total
    label = f"{name}\n{share:.1f}%"
    poly_rows += [
        {"x": x, "y": y, "piece": f"pie{k}", "fill": color, "tip": f"{name}: {value:.1f} ({share:.1f}%)"}
        for x, y in zip(xs, ys, strict=True)
    ]
    mid = (a0 + a1) / 2
    if np.degrees(abs(a0 - a1)) >= MIN_INSIDE_DEG:
        r = (0.62 if np.degrees(abs(a0 - a1)) >= 40 else 0.76) * RADIUS  # narrow slices are wider near the rim
        text_rows.append(
            {"x": shift + r * np.cos(mid), "y": r * np.sin(mid), "label": label, "ink": label_ink(color), "hjust": 0.5}
        )
    else:
        r = 1.08 * RADIUS
        text_rows.append(
            {
                "x": shift + r * np.cos(mid),
                "y": r * np.sin(mid),
                "label": label,
                "ink": INK,
                "hjust": 0.0 if np.cos(mid) >= 0 else 1.0,
            }
        )

# Bar geometry: upright, centred on the pie's middle height, taller than the merged slice's chord
chord = 2 * RADIUS * np.sin(min(span, np.pi) / 2)
bar_h = min(2 * RADIUS, max(1.75 * RADIUS, 1.15 * chord))
bar_x0 = EXPLODE + RADIUS + BAR_GAP
bar_x1 = bar_x0 + BAR_WIDTH
shades = np.linspace(-0.32, 0.48, len(bar)) if len(bar) > 1 else np.array([0.0])
top = bar_h / 2
outside = []
for j, (name, value) in enumerate(zip(bar[CATEGORY], bar[VALUE], strict=True)):
    h = bar_h * value / other
    t = shades[j]
    color = hex_mix(merged_color, "#000000", -t) if t < 0 else hex_mix(merged_color, "#FFFFFF", t)
    share = 100 * value / total
    poly_rows += [
        {"x": x, "y": y, "piece": f"bar{j}", "fill": color, "tip": f"{name}: {value:.1f} ({share:.1f}%)"}
        for x, y in [(bar_x0, top), (bar_x1, top), (bar_x1, top - h), (bar_x0, top - h)]
    ]
    centre = top - h / 2
    if value / other >= MIN_INSIDE_SHARE:
        text_rows.append(
            {
                "x": (bar_x0 + bar_x1) / 2,
                "y": centre,
                "label": f"{name}\n{share:.1f}%",
                "ink": label_ink(color),
                "hjust": 0.5,
            }
        )
    else:
        outside.append((centre, f"{name} {share:.1f}%"))
    top -= h

# Outside segment labels: at their segment's height, spaced apart where segments are thin
min_gap = 0.13 * RADIUS
placed = []
for centre, label in outside:
    y = centre if not placed or placed[-1] - centre >= min_gap else placed[-1] - min_gap
    placed.append(y)
    leader_rows.append({"x": bar_x1 + 0.03, "y": centre, "xend": bar_x1 + 0.2, "yend": y})
    text_rows.append({"x": bar_x1 + 0.24, "y": y, "label": label, "ink": INK, "hjust": 0.0})

corner_x = EXPLODE + RADIUS * np.cos(span / 2)
corner_y = RADIUS * np.sin(span / 2)
connectors = pd.DataFrame(
    {"x": [corner_x, corner_x], "y": [corner_y, -corner_y], "xend": [bar_x0, bar_x0], "yend": [bar_h / 2, -bar_h / 2]}
)
polys = pd.DataFrame(poly_rows)
texts = pd.DataFrame(text_rows)
title = "Where Visitors Spend · pie-breakout-bar · python · letsplot · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_polygon(
        aes(x="x", y="y", group="piece", fill="fill"),
        data=polys,
        color=PAGE_BG,
        size=0.9,
        tooltips=layer_tooltips().line("@tip"),
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=connectors, color=INK_MUTED, size=0.6, tooltips="none"
    )
    + scale_fill_identity()
    + scale_color_identity()
    + coord_fixed(ratio=1)
    + labs(
        title=title,
        subtitle=f"{VALUE}, total {total:.1f} · the {n_bar} smallest categories are broken out into the bar",
    )
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, face="bold"),
        plot_subtitle=element_text(color=INK_SOFT, size=11),
    )
)
if leader_rows:
    plot += geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=pd.DataFrame(leader_rows),
        color=INK_MUTED,
        size=0.5,
        tooltips="none",
    )
for hj in sorted(texts["hjust"].unique()):
    plot += geom_text(
        aes(x="x", y="y", label="label", color="ink"),
        data=texts[texts["hjust"] == hj],
        size=5.6,
        hjust=hj,
        lineheight=1.1,
        fontface="bold",
    )

plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
