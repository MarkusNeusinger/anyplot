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
GRID_LINE = "#D8D6D0" if THEME == "light" else "#3A3A36"

# Imprint palette: all eight positions in canonical order; the first is the single series color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Temperature (°C)"  # role: value

# Data: monthly mean temperature (°C) for a temperate European city, 1991-2020.
# Replace this block with your own table, for example df = pd.read_csv("monthly.csv")
np.random.seed(42)
years = np.arange(1991, 2021)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Seasonal baseline + gentle warming trend (0.045 degC/year, about 1.3 degC over 30 years)
seasonal_base = np.array([-1.0, 1.2, 5.5, 10.8, 15.6, 19.4, 21.3, 20.9, 16.7, 11.2, 5.0, 0.8])
warming = 0.045
records = []
for m_idx, month in enumerate(month_names):
    for y_idx, year in enumerate(years):
        temp = seasonal_base[m_idx] + warming * y_idx + np.random.normal(0, 0.7)
        records.append({SEASON: month, CYCLE: year, VALUE: round(temp, 2)})
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
# Each season is a group laid out in order of appearance; GROUP_GAP empty units separate the groups
GROUP_GAP = 2
df = df.sort_values(CYCLE, kind="stable")  # chronological inside each season; seasons keep their order
seasons = list(df[SEASON].unique())
group_idx = pd.factorize(df[SEASON])[0]
group_len = df.groupby(SEASON, sort=False)[CYCLE].transform("size")
group_width = int(group_len.max()) + GROUP_GAP
df["x_pos"] = group_idx * group_width + df.groupby(SEASON, sort=False).cumcount()

# Per-season mean reference line, spanning that season's subseries
means = df.groupby(SEASON, sort=False).agg(
    mean=(VALUE, "mean"), top=(VALUE, "max"), x_first=("x_pos", "min"), x_last=("x_pos", "max")
)
means["x_start"] = means["x_first"] - 0.5
means["x_end"] = means["x_last"] + 0.5
means["x_center"] = (means["x_first"] + means["x_last"]) / 2
means["label"] = means["mean"].round(1).astype(str) + "°C"
span = df[VALUE].max() - df[VALUE].min()
means["label_y"] = means["top"] + 0.04 * span  # label sits above the season's highest point

# Subtle vertical dividers centered in the gaps between seasons
divider_xs = [g * group_width - GROUP_GAP / 2 for g in range(1, len(seasons))]
y_lo = df[VALUE].min() - 0.06 * span
y_hi = df[VALUE].max() + 0.06 * span
dividers = pd.DataFrame({"x": divider_xs, "y": y_lo, "yend": y_hi})

title = "line-cycle-seasonal · python · letsplot · anyplot.ai"
title_size = 16  # title is shorter than the 67-char baseline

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
    + geom_line(data=df, mapping=aes(x="x_pos", y=VALUE, group=SEASON), color=IMPRINT_PALETTE[0], size=0.9)
    # Seasonal mean reference lines (key visual for comparing seasons)
    + geom_segment(data=means, mapping=aes(x="x_start", xend="x_end", y="mean", yend="mean"), color=INK, size=1.5)
    # Mean temperature annotations — letsplot geom_text labels each season's average
    + geom_text(
        data=means,
        mapping=aes(x="x_center", y="label_y", label="label"),
        color=INK_SOFT,
        size=4.5,
        vjust=0.5,
        hjust=0.5,
    )
    + scale_x_continuous(breaks=means["x_center"].tolist(), labels=seasons)
    + labs(x=SEASON, y=VALUE, title=title)
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
