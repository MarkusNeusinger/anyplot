""" anyplot.ai
scatter-text: Scatter Plot with Text Labels Instead of Points
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

GRID = "#D8D7D0" if THEME == "light" else "#3A3A36"  # INK at 15 % over the page
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, then the muted anchor, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314", MUTED]

# Columns: set these to your table's column names
X = "Dimension 1"  # role: x
Y = "Dimension 2"  # role: y
LABEL = "Word"  # role: label
USE = "Topic"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("points.csv")
# Everyday words placed on two dimensions, grouped by topic
rows = [
    ("beetle", 0.58, 0.88, "Insects"),
    ("cello", 0.42, 0.72, "Instruments"),
    ("cricket", 0.28, 0.68, "Insects"),
    ("ferry", 0.18, 0.38, "Vehicles"),
    ("oboe", 0.72, 0.92, "Instruments"),
    ("canoe", 0.22, 0.58, "Vehicles"),
    ("van", 0.12, 0.48, "Vehicles"),
    ("amber", 0.38, 0.80, "Colors"),
    ("teal", 0.48, 0.85, "Colors"),
    ("harp", 0.55, 0.68, "Instruments"),
    ("ladybug", 0.72, 0.62, "Insects"),
    ("tulip", 0.95, 0.90, "Flowers"),
    ("daisy", 0.88, 0.82, "Flowers"),
    ("poppy", 0.82, 0.88, "Flowers"),
    ("lily", 0.78, 0.72, "Flowers"),
    ("dragonfly", 0.32, 0.78, "Insects"),
    ("banjo", 0.35, 0.60, "Instruments"),
    ("chess", 0.48, 0.52, "Games"),
    ("tea", 0.68, 0.78, "Drinks"),
    ("cocoa", 0.62, 0.58, "Drinks"),
    ("cider", 0.52, 0.48, "Drinks"),
    ("domino", 0.42, 0.45, "Games"),
    ("ochre", 0.32, 0.52, "Colors"),
    ("moth", 0.45, 0.62, "Insects"),
    ("rose", 0.90, 0.68, "Flowers"),
    ("iris", 0.85, 0.58, "Flowers"),
    ("bookcase", 0.08, 0.32, "Furniture"),
    ("slipper", 0.05, 0.22, "Footwear"),
    ("scooter", 0.02, 0.12, "Vehicles"),
    ("aster", 0.92, 0.52, "Flowers"),
]
df = pd.DataFrame(rows, columns=[LABEL, X, Y, USE])

# Plot
# Legend order is the data's order; each group takes its own color, any group past the ninth is neutral
groups = list(dict.fromkeys(df[USE]))
group_colors = {g: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_SOFT for i, g in enumerate(groups)}

plot = (
    ggplot(df, aes(x=X, y=Y, color=USE))
    + geom_text(
        aes(label=LABEL),
        size=6,
        alpha=0.9,
        fontface="bold",
        tooltips=layer_tooltips()
        .title(f"@{{{LABEL}}}")
        .line(f"{USE}|@{{{USE}}}")
        .line(f"{X}|@{{{X}}}")
        .line(f"{Y}|@{{{Y}}}"),
    )
    + scale_color_manual(values=[group_colors[g] for g in groups], limits=groups, name=USE)
    + scale_x_continuous(expand=[0.06, 0])
    + labs(title="scatter-text · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=GRID, size=0.5),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.25),
        plot_title=element_text(size=16, color=INK, face="bold"),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
    + ggsize(800, 450)
)

# Save PNG (800 x 450 at scale 4 = 3200 x 1800 px) and the interactive HTML with tooltips
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
