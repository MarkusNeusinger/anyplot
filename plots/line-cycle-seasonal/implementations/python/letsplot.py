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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_LINE = "#D8D6D0" if THEME == "light" else "#3A3A36"

# Imprint palette: all eight positions, the first one colors the subseries
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: season
YEAR = "Year"  # role: cycle
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# Monthly mean temperature (°C) for a temperate European city, 1991–2020
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
seasonal_base = np.array([-1.0, 1.2, 5.5, 10.8, 15.6, 19.4, 21.3, 20.9, 16.7, 11.2, 5.0, 0.8])
warming = 0.045  # °C per year, ~1.3 °C over 30 years
years = np.arange(1991, 2021)
records = []
for base, name in zip(seasonal_base, month_names, strict=True):
    for y_idx, year in enumerate(years):
        records.append(
            {MONTH: name, YEAR: year, TEMPERATURE: round(base + warming * y_idx + np.random.normal(0, 0.7), 2)}
        )
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
# Each month occupies one group: its observations plus a 2-unit gap
df = df.sort_values(YEAR, kind="stable")
season_idx = pd.Series(pd.factorize(df[MONTH])[0], index=df.index)
cycle_idx = df.groupby(MONTH, sort=False).cumcount()
group_width = df.groupby(MONTH, sort=False).size().max() + 2
df["x_pos"] = season_idx * group_width + cycle_idx
df["season_idx"] = season_idx

# Per-month mean reference line spanning the group's width
means = (
    df.groupby(MONTH, sort=False)
    .agg(season_idx=("season_idx", "first"), mean=(TEMPERATURE, "mean"), n=(YEAR, "size"))
    .reset_index()
)
means["x_start"] = means["season_idx"] * group_width - 0.5
means["x_end"] = means["x_start"] + means["n"]
means["x_center"] = means["season_idx"] * group_width + (means["n"] - 1) / 2
means["label"] = means["mean"].round(1).astype(str) + "°C"
means["label_y"] = means["mean"] + 0.8

# Subtle vertical dividers between month groups
divider_xs = [m * group_width - 1.0 for m in range(1, len(means))]
y_lo = df[TEMPERATURE].min() - 1.5
y_hi = df[TEMPERATURE].max() + 1.5
dividers = pd.DataFrame(
    {"x": divider_xs, "xend": divider_xs, "y": [y_lo] * len(divider_xs), "yend": [y_hi] * len(divider_xs)}
)

title = "line-cycle-seasonal · python · letsplot · anyplot.ai"
title_size = 16  # 52 chars, below the long-title threshold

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
    + geom_segment(data=dividers, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_MUTED, size=0.4)
    # Subseries: chronological line per month
    + geom_line(data=df, mapping=aes(x="x_pos", y=TEMPERATURE, group=MONTH), color=IMPRINT_PALETTE[0], size=0.9)
    # Seasonal mean reference lines (key visual for comparing seasons)
    + geom_segment(data=means, mapping=aes(x="x_start", xend="x_end", y="mean", yend="mean"), color=INK, size=1.5)
    # Mean temperature annotations
    + geom_text(
        data=means,
        mapping=aes(x="x_center", y="label_y", label="label"),
        color=INK_SOFT,
        size=3.5,
        vjust=0.5,
        hjust=0.5,
    )
    + scale_x_continuous(breaks=means["x_center"].tolist(), labels=means[MONTH].tolist())
    + labs(x=MONTH, y=TEMPERATURE, title=title)
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
