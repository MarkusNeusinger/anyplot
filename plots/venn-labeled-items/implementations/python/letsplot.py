"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    geom_polygon,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the standard symmetric three-circle layout
RADIUS = 1.5
CENTERS = [(-0.85, 0.50), (0.85, 0.50), (0.00, -1.00)]  # circles A, B, C
NAME_OFFSETS = [(-1.3, 1.45), (1.3, 1.45), (0.00, -1.85)]  # category name, from each circle's center
NAME_HJUST = [1.0, 0.0, 0.5]  # aligned away from the diagram's center
MARGIN_X = 1.55  # empty space left and right of the circles
HEADROOM = 1.3  # height above the circles for the kicker and title line

# Columns: set these to your table's column names
ITEM = "item"  # role: item
CIRCLE_A = "Overhyped"  # role: circle_a
CIRCLE_B = "Actually Useful"  # role: circle_b
CIRCLE_C = "Secretly Loved"  # role: circle_c
X = "x"  # role: extra
Y = "y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
# One row per item; the circle columns hold its membership, x and y are the label's place inside its zone
df = pd.DataFrame(
    [
        ("NFTs", True, False, False, -1.60, 1.15),
        ("Metaverse", True, False, False, -1.60, 0.65),
        ("Smart Fridges", True, False, False, -1.60, 0.25),
        ("Google Maps", False, True, False, 1.60, 1.15),
        ("Spreadsheets", False, True, False, 1.60, 0.65),
        ("Calendar Apps", False, True, False, 1.60, 0.25),
        ("Roller Skating", False, False, True, 0.00, -1.65),
        ("Soap Operas", False, False, True, 0.00, -2.10),
        ("ChatGPT", True, True, False, 0.00, 1.20),
        ("Smartwatches", True, True, False, 0.00, 0.85),
        ("Crocs", True, False, True, -0.95, -0.25),
        ("Vinyl Records", True, False, True, -0.80, -0.65),
        ("Podcasts", False, True, True, 0.90, -0.25),
        ("Spotify", False, True, True, 0.95, -0.65),
        ("Sourdough", True, True, True, 0.00, 0.15),
        ("TikTok", True, True, True, 0.00, -0.30),
        ("Beige Walls", False, False, False, -3.10, -2.50),
    ],
    columns=[ITEM, CIRCLE_A, CIRCLE_B, CIRCLE_C, X, Y],
)

# Plot: reads only df and the constants above
theta = np.linspace(0, 2 * np.pi, 240)
centers = np.array(CENTERS)
half = centers[:, 0].max() + RADIUS + MARGIN_X
content_top = centers[:, 1].max() + RADIUS + HEADROOM
content_bottom = min(cy + dy for (_, cy), (_, dy) in zip(CENTERS, NAME_OFFSETS, strict=True)) - 0.2
mid_y = (content_top + content_bottom) / 2  # centre the whole block, titles included
xlim = [-half, half]
ylim = [mid_y - half, mid_y + half]  # square panel: fills the square canvas

names = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
items = df

plot = ggplot() + coord_fixed(xlim=xlim, ylim=ylim)

# Three overlapping circles with semi-transparent fills
for i, (cx, cy) in enumerate(CENTERS):
    circle_df = pd.DataFrame({X: cx + RADIUS * np.cos(theta), Y: cy + RADIUS * np.sin(theta)})
    plot += geom_polygon(
        aes(x=X, y=Y), data=circle_df, fill=IMPRINT_PALETTE[i], color=IMPRINT_PALETTE[i], alpha=0.22, size=0.7
    )

# Item labels (serif, INK)
plot += geom_text(aes(x=X, y=Y, label=ITEM), data=items, size=5.5, family="serif", color=INK)

# Category names outside each circle, in the circle's color
for i, name in enumerate(names):
    dx, dy = NAME_OFFSETS[i]
    plot += geom_text(
        x=CENTERS[i][0] + dx,
        y=CENTERS[i][1] + dy,
        label=name,
        size=7,
        family="serif",
        fontface="bold",
        color=IMPRINT_PALETTE[i],
        hjust=NAME_HJUST[i],
    )

# Hint above the outside items
outside = items[~items[names].any(axis=1)]
if len(outside):
    plot += geom_text(
        x=outside[X].mean(),
        y=outside[Y].max() + 0.30,
        label="(neither here nor there)",
        size=3.5,
        family="serif",
        fontface="italic",
        color=INK_MUTED,
        hjust=0.5,
    )

# Editorial kicker + canonical anyplot.ai title line
mid = sum(xlim) / 2
plot += geom_text(
    x=mid, y=content_top - 0.30, label="Chartgeist 2026", size=9, family="serif", fontface="bold_italic", color=INK
)
plot += geom_text(
    x=mid,
    y=content_top - 0.80,
    label="venn-labeled-items · python · letsplot · anyplot.ai",
    size=5,
    family="serif",
    color=INK_MUTED,
)

# Style: gridless editorial background
plot += theme_void() + theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    legend_position="none",
)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
