""" anyplot.ai
bubble-packed: Basic Packed Bubble Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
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
    geom_point,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_manual,
    scale_size_identity,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order; the first group leads as brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# The layout is scaled to the largest circle, so it looks the same whatever the unit or size of the values
MAX_RADIUS = 18.0  # radius of the largest circle, in layout units
SAME_GROUP_GAP = 0.085  # gap between circles of one group, as a share of MAX_RADIUS
OTHER_GROUP_GAP = 0.32  # gap between circles of different groups, as a share of MAX_RADIUS
LIGHT_TEXT = "#FFFFFF"  # in-bubble text on dark fills
DARK_TEXT = "#1A1A17"  # in-bubble text on light fills
NAME_SHARE = 0.35  # circles above this share of the largest value carry their name
VALUE_SHARE = 0.52  # circles above this share of the largest value also carry the value

# Columns: set these to your table's column names
LABEL = "Department"  # role: label
VALUE = "Budget ($M)"  # role: value
DIVISION = "Division"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("budgets.csv")
df = pd.DataFrame(
    {
        LABEL: [
            "Engineering",
            "Marketing",
            "Sales",
            "Operations",
            "HR",
            "Finance",
            "R&D",
            "Customer Support",
            "Legal",
            "IT",
            "Product",
            "Design",
            "Analytics",
            "QA",
            "Security",
        ],
        VALUE: [85, 62, 58, 45, 32, 48, 72, 38, 22, 55, 68, 35, 42, 28, 30],
        DIVISION: [
            "Tech",
            "Business",
            "Business",
            "Operations",
            "Operations",
            "Operations",
            "Tech",
            "Operations",
            "Operations",
            "Tech",
            "Tech",
            "Tech",
            "Tech",
            "Tech",
            "Tech",
        ],
    }
)

# Plot
values = df[VALUE].to_numpy(dtype=float)
divisions = df[DIVISION].tolist()
groups = list(dict.fromkeys(divisions))
n = len(df)

# Circle packing with group-based spatial clustering; circle area encodes the value
radii = np.sqrt(values / np.nanmax(values)) * MAX_RADIUS
same_gap = SAME_GROUP_GAP * MAX_RADIUS
other_gap = OTHER_GROUP_GAP * MAX_RADIUS
group_angles = {g: i * 2 * np.pi / len(groups) for i, g in enumerate(groups)}
group_masks = {g: np.array([d == g for d in divisions]) for g in groups}

rng = np.random.default_rng(42)
x = np.zeros(n, dtype=float)
y = np.zeros(n, dtype=float)
for i in range(n):
    angle = group_angles[divisions[i]] + rng.uniform(-0.4, 0.4)
    r_init = rng.uniform(0.15, 1.1) * MAX_RADIUS
    x[i] = r_init * np.cos(angle)
    y[i] = r_init * np.sin(angle)

# Force-directed packing: gravity and group attraction pull the circles together, then collisions are
# resolved until no pair is closer than its gap; the last passes use collision resolution only
settled = False
for step in range(20000):
    if step < 1500:
        x *= 0.995
        y *= 0.995
        for mask in group_masks.values():
            if mask.sum() > 1:
                x[mask] += (x[mask].mean() - x[mask]) * 0.04
                y[mask] += (y[mask].mean() - y[mask]) * 0.04

    settled = True
    for i in range(n):
        for j in range(i + 1, n):
            dx = x[j] - x[i]
            dy = y[j] - y[i]
            dist = np.sqrt(dx * dx + dy * dy)
            spacing = other_gap if divisions[i] != divisions[j] else same_gap
            min_dist = radii[i] + radii[j] + spacing
            if dist < min_dist * 1.0005:
                settled = False
                ux, uy = (dx / dist, dy / dist) if dist > 0 else (1.0, 0.0)
                push = (min_dist * 1.001 - dist) / 2
                x[i] -= ux * push
                y[i] -= uy * push
                x[j] += ux * push
                y[j] += uy * push

    if step >= 1500 and settled:
        break

x -= x.mean()
y -= y.mean()

# Layout columns: position from the packing, diameter in data units for geom_point size_unit="x"
abbrev = {"Customer Support": "Support", "Operations": "Ops"}
names = [abbrev.get(c, c) for c in df[LABEL]]
share = values / np.nanmax(values)
df = df.assign(
    pack_x=x,
    pack_y=y,
    diameter=radii * 2,
    display_label=[
        f"{name}\n${v:.0f}M" if s > VALUE_SHARE else (name if s > NAME_SHARE else "")
        for name, v, s in zip(names, values, share, strict=True)
    ],
    budget_text=[f"${v:.0f}M" for v in values],
)

# Axis limits ensuring all circles are fully visible
x_lo, x_hi = (x - radii).min(), (x + radii).max()
y_lo, y_hi = (y - radii).min(), (y + radii).max()
pad = (x_hi - x_lo) * 0.02

# Colors looked up per group, in order of first appearance
palette = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}


# In-bubble text: whichever of white and dark ink has the higher contrast against the fill
def luminance(hex_color):
    channels = [int(hex_color[k : k + 2], 16) / 255 for k in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_color_for(fill):
    lum = luminance(fill)
    white_contrast = 1.05 / (lum + 0.05)
    dark_contrast = (lum + 0.05) / (luminance(DARK_TEXT) + 0.05)
    return LIGHT_TEXT if white_contrast > dark_contrast else DARK_TEXT


df = df.assign(text_color=[text_color_for(palette[d]) for d in divisions])

# Subtitle claim computed from the data: the group with the largest total
totals = df.groupby(DIVISION, sort=False)[VALUE].sum()
lead = totals.idxmax()
lead_count = int((df[DIVISION] == lead).sum())
lead_share = totals[lead] / totals.sum() * 100
subtitle = f"{lead} departments dominate — {lead_count} of {n} teams control {lead_share:.0f}% of total budget"

# Title scaled off the 67-char baseline (see prompts/plot-generator.md)
title = "Department Budget Allocation · bubble-packed · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

plot = (
    ggplot(df)
    + geom_point(
        aes(x="pack_x", y="pack_y", fill=DIVISION, size="diameter"),
        shape=21,
        color=PAGE_BG,
        stroke=1.5,
        alpha=0.92,
        size_unit="x",
        tooltips=(
            layer_tooltips().title(f"@{{{LABEL}}}").line("Budget|@budget_text").line(f"{DIVISION}|@{{{DIVISION}}}")
        ),
    )
    + scale_size_identity(guide="none")
    + geom_text(aes(x="pack_x", y="pack_y", label="display_label", color="text_color"), size=5, fontface="bold")
    + scale_color_identity()
    + scale_fill_manual(values=palette, breaks=groups)
    + guides(fill=guide_legend(nrow=1))
    + coord_fixed()
    + xlim(x_lo - pad, x_hi + pad)
    + ylim(y_lo - pad, y_hi + pad)
    + labs(title=title, subtitle=subtitle, fill=DIVISION)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, color=INK, hjust=0.5),
        plot_subtitle=element_text(size=11, color=INK_SOFT, hjust=0.5),
        legend_position="bottom",
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
    )
)

# The fixed aspect leaves transparent strips; a one-panel grid paints the whole square canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save (square: ggsize 600 x scale 4 = 2400 x 2400 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
