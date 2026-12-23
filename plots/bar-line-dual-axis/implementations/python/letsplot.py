"""anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-23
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
    geom_bar,
    geom_line,
    geom_point,
    ggdeck,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    layer_tooltips,
    scale_x_discrete,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: columns take position 1, the line position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BAR_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
MONTH = "Month (2025)"  # role: period
UNITS = "Gearboxes assembled (units)"  # role: bar_value
FIRST_PASS_YIELD = "First-pass yield (%)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("assembly_line.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        UNITS: [1840, 1910, 2075, 2160, 2290, 2420, 2185, 1960, 2380, 2510, 2640, 2215],
        FIRST_PASS_YIELD: [94.2, 94.8, 93.9, 92.7, 91.8, 90.6, 92.4, 94.1, 93.3, 92.1, 91.2, 93.6],
    }
)

# Plot: reads only df and the constants above
periods = df[MONTH].astype(str).tolist()
bar_top = df[UNITS].max() * 1.12

# An explicit pad of 0.6 on the columns' discrete axis lands at 0.6 plus half the bar width;
# the line layer pads by that sum, so every marker sits over its own column and month label
BAR_WIDTH = 0.68
X_PAD = 0.6 + BAR_WIDTH / 2

# The line axis follows its own data range with a margin, independent of the columns
line_min, line_max = df[FIRST_PASS_YIELD].min(), df[FIRST_PASS_YIELD].max()
line_pad = (line_max - line_min) * 0.25 if line_max > line_min else max(abs(line_max) * 0.05, 1.0)
line_lo, line_hi = line_min - line_pad, line_max + line_pad

base_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12),
    axis_text=element_text(size=10),
    axis_title_x=element_text(color=INK),
    axis_text_x=element_text(color=INK_SOFT),
    axis_line_x=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    legend_position="none",
)

# Bottom layer: the columns on the left axis
columns = (
    ggplot(df, aes(x=MONTH))
    + geom_bar(
        aes(y=UNITS),
        stat="identity",
        fill=BAR_COLOR,
        width=BAR_WIDTH,
        size=0,
        tooltips=layer_tooltips().line(f"{MONTH}|@{{{MONTH}}}").line(f"{UNITS}|@{{{UNITS}}}"),
    )
    + scale_x_discrete(limits=periods, expand=[0, 0.6])
    + scale_y_continuous(name=UNITS, limits=[0, bar_top], expand=[0, 0], format=",d")
    + base_theme
    + theme(
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        axis_title_y=element_text(color=BAR_COLOR, face="bold"),
        axis_text_y=element_text(color=BAR_COLOR),
        axis_line_y=element_blank(),
    )
)

# Top layer: the line on its own right axis; ggdeck aligns both drawing areas and shares x
line = (
    ggplot(df, aes(x=MONTH, y=FIRST_PASS_YIELD))
    + geom_line(color=LINE_COLOR, size=1.3, tooltips="none")
    + geom_point(
        color=LINE_COLOR,
        fill=PAGE_BG,
        shape=21,
        size=3.2,
        stroke=1.6,
        tooltips=layer_tooltips().line(f"{MONTH}|@{{{MONTH}}}").line(f"{FIRST_PASS_YIELD}|@{{{FIRST_PASS_YIELD}}}"),
    )
    + scale_x_discrete(limits=periods, expand=[0, X_PAD])
    + scale_y_continuous(
        name=FIRST_PASS_YIELD, position="right", limits=[line_lo, line_hi], expand=[0, 0], format=".1f"
    )
    + base_theme
    + theme(
        plot_background=element_blank(),
        panel_background=element_blank(),
        panel_grid_major_y=element_blank(),
        axis_title_x=element_blank(),
        axis_text_x=element_blank(),
        axis_line_x=element_blank(),
        axis_title_y=element_text(color=LINE_COLOR, face="bold"),
        axis_text_y=element_text(color=LINE_COLOR),
        axis_line_y=element_line(color=LINE_COLOR, size=0.6),
    )
)

title = "Gearbox Output and Yield · bar-line-dual-axis · python · letsplot · anyplot.ai"
title_size = max(round(16 * 67 / len(title)), 11) if len(title) > 67 else 16

plot = (
    ggdeck([columns, line])
    + ggtitle(title)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, face="bold", margin=[0, 0, 6, 16]),
        plot_margin=[14, 16, 10, 16],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
