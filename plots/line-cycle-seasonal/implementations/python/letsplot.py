"""anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Created: 2026-06-15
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
    geom_line,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    scale_x_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_LINE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"  # INK at 15 %

# Imprint palette: all eight positions in canonical order; position 1 colors the subseries
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 2  # empty x-units between neighbouring seasonal groups

# Columns: set these to your table's column names
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# Monthly mean temperature of a temperate European city, 1991-2020, one row per month and year
np.random.seed(42)
years = np.arange(1991, 2021)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
seasonal_base = np.array([-1.0, 1.2, 5.5, 10.8, 15.6, 19.4, 21.3, 20.9, 16.7, 11.2, 5.0, 0.8])
warming = 0.045  # degC per year, about 1.3 degC over 30 years
records = []
for m_idx, month in enumerate(month_names):
    for y_idx, year in enumerate(years):
        temp = seasonal_base[m_idx] + warming * y_idx + np.random.normal(0, 0.7)
        records.append({SEASON: month, CYCLE: year, VALUE: round(temp, 2)})
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
seasons = list(df[SEASON].unique())
n_cycles = int(df.groupby(SEASON, sort=False).size().max())
group_width = n_cycles + GAP
df["x_pos"] = df[SEASON].map(seasons.index) * group_width + df.groupby(SEASON, sort=False).cumcount()
df["group"] = df[SEASON].map(seasons.index)

# Per-season mean reference line endpoints
means = df.groupby(SEASON, sort=False)[VALUE].mean().reset_index()
means["x_start"] = np.arange(len(seasons)) * group_width - 0.5
means["x_end"] = means["x_start"] + n_cycles
means["x_center"] = means["x_start"] + n_cycles / 2
means["label"] = means[VALUE].round(1).astype(str) + "°C"
means["label_y"] = means[VALUE] + 0.8

# Subtle vertical dividers between groups
divider_xs = [m * group_width - GAP / 2 for m in range(1, len(seasons))]
y_lo = df[VALUE].min() - 1.5
y_hi = df[VALUE].max() + 1.5
dividers = pd.DataFrame({"x": divider_xs, "y": y_lo, "yend": y_hi})

# X-axis tick at the center of each group
tick_breaks = list(means["x_center"])

title = "line-cycle-seasonal · python · letsplot · anyplot.ai"
title_size = 16

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major=element_line(color=GRID_LINE, size=0.25),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=title_size),
    legend_position="none",
)

plot = (
    ggplot()
    # Subtle vertical dividers between month groups
    + geom_segment(data=dividers, mapping=aes(x="x", xend="x", y="y", yend="yend"), color=INK_MUTED, size=0.4)
    # Subseries: chronological line per month
    + geom_line(data=df, mapping=aes(x="x_pos", y=VALUE, group="group"), color=IMPRINT_PALETTE[0], size=0.9)
    # Seasonal mean reference lines (key visual for comparing seasons)
    + geom_segment(data=means, mapping=aes(x="x_start", xend="x_end", y=VALUE, yend=VALUE), color=INK, size=1.5)
    # Mean temperature annotations — letsplot geom_text labels each season's average
    + geom_text(
        data=means,
        mapping=aes(x="x_center", y="label_y", label="label"),
        color=INK_SOFT,
        size=3.5,
        vjust=0.5,
        hjust=0.5,
    )
    + scale_x_continuous(breaks=tick_breaks, labels=seasons)
    + labs(x=SEASON, y=VALUE, title=title)
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
