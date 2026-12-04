"""anyplot.ai
density-basic: Basic Density Plot
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-05-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_density,
    geom_segment,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns
FINISH_TIME = "Finish Time (minutes)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("times.csv")
# Marathon finish times: three runner groups with realistic right skew
np.random.seed(42)
finish_minutes = np.concatenate(
    [
        np.random.normal(240, 25, 350),  # Main pack (~4 hour runners)
        np.random.normal(200, 15, 100),  # Competitive runners (~3:20)
        np.random.normal(300, 20, 50),  # Casual runners (~5 hours)
    ]
)
df = pd.DataFrame({FINISH_TIME: np.clip(finish_minutes, 140, 400)})

# Plot
title = "density-basic · python · letsplot · anyplot.ai"

# Rug: one short vertical tick per observation, its height tied to the density scale
rug_df = df.assign(rug_base=0.0, rug_top=0.015 / df[FINISH_TIME].std())

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=11),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=16),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
)

plot = (
    ggplot(df, aes(x=FINISH_TIME))
    + geom_density(
        fill=BRAND,
        color=BRAND,
        alpha=0.35,
        size=1.5,
        kernel="gaussian",
        adjust=0.85,
        trim=True,
        tooltips=layer_tooltips().line("density|@..density.."),
    )
    + geom_segment(
        data=rug_df,
        mapping=aes(x=FINISH_TIME, y="rug_base", xend=FINISH_TIME, yend="rug_top"),
        color=BRAND,
        alpha=0.40,
        size=0.6,
    )
    + labs(x=FINISH_TIME, y="Density", title=title)
    + scale_x_continuous()
    + scale_y_continuous(expand=[0, 0, 0.15, 0], format=".3f")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save — theme-suffixed filenames, scale=4 → 3200×1800 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
