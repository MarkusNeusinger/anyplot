""" anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F405
from lets_plot.export import ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VARIABLES = ["Shell Length (mm)", "Shell Height (mm)", "Shell Width (mm)", "Weight (g)"]  # role: variable_
SPECIES = "Mussel Bed"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("mussels.csv")
rng = np.random.default_rng(42)
n_per_bed = 50
# (mean, std) of shell length in mm and the height/width shape ratios per bed
beds = {"Inner Bay": (46, 6, 0.52, 0.41), "Harbor Wall": (58, 7, 0.49, 0.39), "Outer Reef": (69, 6, 0.47, 0.38)}
frames = []
for name, (len_mean, len_std, height_ratio, width_ratio) in beds.items():
    length = np.clip(rng.normal(len_mean, len_std, n_per_bed), 34, 79)
    height = length * height_ratio * rng.normal(1, 0.04, n_per_bed)
    width = length * width_ratio * rng.normal(1, 0.04, n_per_bed)
    # weight follows about the third power of the length
    weight = 1.0e-4 * length**3 * rng.normal(1, 0.05, n_per_bed)
    frames.append(pd.DataFrame(dict(zip(VARIABLES, [length, height, width, weight], strict=True)) | {SPECIES: name}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
n_vars = len(VARIABLES)

# Shared axis range per variable so a point can be traced across the grid
limits = {}
for var in VARIABLES:
    low, high = df[var].min(), df[var].max()
    pad = (high - low) * 0.06
    limits[var] = [low - pad, high + pad]

# Two to four round tick values per variable: the finest round step that keeps at most four inside the limits
breaks = {}
for var in VARIABLES:
    for step in (1, 2, 5, 10, 20, 25, 50, 100):
        ticks = [
            t for t in np.arange(np.ceil(limits[var][0] / step) * step, limits[var][1], step) if t >= limits[var][0]
        ]
        if len(ticks) <= 4:
            break
    breaks[var] = ticks

# Grid geometry (fractions of the canvas)
margin_top = 0.07
margin_bottom = 0.0
margin_side = 0.01

cell_theme = theme(
    axis_title=element_blank(),
    axis_text=element_text(size=9, color=INK_SOFT),
    legend_position="bottom",
    legend_text=element_text(size=12, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
    legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_minor=element_blank(),
    panel_grid_major=element_line(color=GRID, size=0.3),
)

# Full-canvas background layer, drawn first so the margins carry the page color
background = ggplot() + geom_blank() + theme_void() + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

cells = []
for i, var_y in enumerate(VARIABLES):
    for j, var_x in enumerate(VARIABLES):
        if i == j:
            # Diagonal: histogram of the variable, one layer per species
            p = (
                ggplot(df, aes(x=var_x, fill=SPECIES))
                + geom_histogram(alpha=0.7, bins=15, position="identity", color=PAGE_BG, size=0.3)
                + scale_fill_manual(values=IMPRINT_PALETTE)
                + scale_x_continuous(limits=limits[var_x], breaks=breaks[var_x])
            )
        else:
            # Off-diagonal: scatter of the pair
            p = (
                ggplot(df, aes(x=var_x, y=var_y, color=SPECIES))
                + geom_point(size=2.0, alpha=0.7)
                + scale_color_manual(values=IMPRINT_PALETTE, guide="none")
                + scale_x_continuous(limits=limits[var_x], breaks=breaks[var_x])
                + scale_y_continuous(limits=limits[var_y], breaks=breaks[var_y])
            )
        p = p + theme_minimal() + cell_theme
        if i == j:
            # Count ticks would read as values of the row variable, so the diagonal has none
            p = p + theme(axis_text_y=element_blank())

        # Variable names along the bottom edge (last row) and the left edge (first column)
        if i == n_vars - 1:
            p = p + labs(x=var_x) + theme(axis_title_x=element_text(size=11, color=INK))
        if j == 0:
            p = p + labs(y=var_y) + theme(axis_title_y=element_text(size=11, color=INK))
        cells.append(p)

# align=True lines the panel edges up across cells whose tick labels differ in width
grid = gggrid(cells, ncol=n_vars, align=True, guides="collect") + theme(
    legend_position="bottom",
    legend_text=element_text(size=12, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
    legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
)

# Title
title_plot = (
    ggplot()
    + geom_blank()
    + ggtitle("Mussels · scatter-matrix · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(plot_title=element_text(size=18, hjust=0.5, face="bold", color=INK), plot_background=element_blank())
)

plots = [background, grid, title_plot]
regions = [
    (0, 0, 1, 1, 0, 0),
    (margin_side, margin_top, 1.0 - 2 * margin_side, 1.0 - margin_top - margin_bottom, 0, 0),
    (0, 0, 1, margin_top, 0, 0),
]
combined = ggbunch(plots, regions) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save: scale 4 gives 2400 x 2400 px
ggsave(combined, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(combined, filename=f"plot-{THEME}.html", path=".")
