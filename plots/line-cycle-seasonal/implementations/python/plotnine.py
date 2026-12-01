"""anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os
import sys


# Prevent this file from shadowing the installed plotnine package
sys.path = [p for p in sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_segment,
    geom_vline,
    ggplot,
    labs,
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

# Imprint palette — theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # always first series — subseries lines
MEAN_COLOR = IMPRINT_PALETTE[2]  # blue — mean reference lines

# Constants
TITLE = "line-cycle-seasonal · python · plotnine · anyplot.ai"
GROUP_WIDTH = 1.0  # each seasonal group occupies this much of the x axis
GAP = 0.35  # empty space between neighbouring groups

# Columns: set these to your table's column names
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Avg Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# Monthly average temperature (°C), temperate mid-latitude city, 2000–2024
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
years = np.arange(2000, 2025)
month_index = np.repeat(np.arange(len(month_names)), len(years))
year_index = np.tile(np.arange(len(years)), len(month_names))
# Northern-hemisphere seasonal baseline (cosine peaking in July) plus a slow warming trend and noise
seasonal = 13.5 + 11.5 * np.cos(np.pi * (month_index - 6) / 6)
df = pd.DataFrame(
    {
        SEASON: np.array(month_names)[month_index],
        CYCLE: years[year_index],
        VALUE: seasonal + 0.035 * year_index + np.random.normal(0, 0.9, len(month_index)),
    }
)

# Plot
X_POS, X_START, X_END, MEAN = "x_pos", "x_start", "x_end", "mean"
seasons = df[SEASON].dropna().unique().tolist()
step = GROUP_WIDTH + GAP

# Spread each group's cycles left to right across its slot
slot = df[SEASON].map({s: i for i, s in enumerate(seasons)})
rank = df.groupby(SEASON, sort=False)[CYCLE].rank(method="first") - 1
span = df.groupby(SEASON, sort=False)[CYCLE].transform("count") - 1
df[X_POS] = slot * step + rank / span * GROUP_WIDTH

# Mean reference segment per group, slightly wider than its subseries
mean_df = df.groupby(SEASON, sort=False)[VALUE].mean().rename(MEAN).reset_index()
mean_df[X_START] = np.arange(len(mean_df)) * step - 0.05
mean_df[X_END] = mean_df[X_START] + GROUP_WIDTH + 0.1

x_breaks = [i * step + GROUP_WIDTH / 2 for i in range(len(seasons))]
divider_x = [i * step - GAP / 2 for i in range(1, len(seasons))]

# Title with length-aware fontsize scaling
title_size = max(8, round(12 * (67 / len(TITLE) if len(TITLE) > 67 else 1.0)))

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.12),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.5),
    axis_line_y=element_line(color=INK_SOFT, size=0.5),
    axis_ticks=element_blank(),
    axis_title_x=element_blank(),
    axis_title_y=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    plot_title=element_text(color=INK, size=title_size),
    legend_position="none",
)

plot = (
    ggplot(df, aes(x=X_POS, y=VALUE))
    # Subtle vertical dividers between groups
    + geom_vline(xintercept=divider_x, color=INK_SOFT, size=0.3, alpha=0.35)
    # Chronological subseries, one thin line per group
    + geom_line(aes(group=SEASON), color=BRAND, size=0.6, alpha=0.8)
    # Horizontal mean reference lines — the primary seasonal comparison signal
    + geom_segment(
        data=mean_df, mapping=aes(x=X_START, xend=X_END, y=MEAN, yend=MEAN), color=MEAN_COLOR, size=1.8, alpha=0.9
    )
    + scale_x_continuous(breaks=x_breaks, labels=seasons, expand=(0.01, 0))
    + scale_y_continuous(expand=(0.05, 0))
    + labs(y=VALUE, title=TITLE)
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
