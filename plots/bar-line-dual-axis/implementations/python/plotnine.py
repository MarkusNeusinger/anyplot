""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_col,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: columns take position 1, the line position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BAR_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
MONTH = "Month"  # role: period
OBSERVING_HOURS = "Clear-sky observing time (hours)"  # role: bar_value
SEEING = "Median seeing (arcsec)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("observatory_log.csv")
np.random.seed(42)
months = pd.date_range("2025-01-01", periods=12, freq="MS")
winter = np.cos(2 * np.pi * (np.arange(12) - 0.5) / 12)
hours = 205 - 70 * winter + np.random.normal(0, 14, 12)
seeing = 0.78 + 0.22 * winter + np.random.normal(0, 0.04, 12)
df = pd.DataFrame({MONTH: months.strftime("%Y-%m"), OBSERVING_HOURS: hours.round(0), SEEING: seeing.round(2)})

# Plot: reads only df and the constants above
n = len(df)
plot_df = df.assign(position=np.arange(1, n + 1))
bar_top = np.nanmax(plot_df[OBSERVING_HOURS]) * 1.12

# The line keeps its own range: a little outside its smallest and largest value
line_min, line_max = np.nanmin(plot_df[SEEING]), np.nanmax(plot_df[SEEING])
line_pad = 0.12 * (line_max - line_min) if line_max > line_min else 0.1 * abs(line_max) + 0.1
line_lo, line_hi = line_min - line_pad, line_max + line_pad
plot_df["line_y"] = (plot_df[SEEING] - line_lo) / (line_hi - line_lo) * bar_top

# Right axis drawn as geoms: plotnine has no secondary y scale
right_ticks = [t for t in breaks_extended(n=6)((line_lo, line_hi)) if line_lo <= t <= line_hi]
right_axis = pd.DataFrame({"tick": right_ticks})
right_axis["y"] = (right_axis["tick"] - line_lo) / (line_hi - line_lo) * bar_top
right_axis["label"] = right_axis["tick"].map(lambda v: f"{v:.2f}")
axis_x = n + 0.6

title = "bar-line-dual-axis · python · plotnine · anyplot.ai"

plot = (
    ggplot(plot_df, aes(x="position"))
    + geom_col(aes(y=OBSERVING_HOURS), fill=BAR_COLOR, width=0.68, alpha=0.9)
    + geom_line(aes(y="line_y"), color=LINE_COLOR, size=1.4)
    + geom_point(aes(y="line_y"), color=LINE_COLOR, fill=PAGE_BG, size=3.2, stroke=1.3, shape="o")
    + geom_segment(
        aes(x="x", xend="x", y="y", yend="yend"),
        data=pd.DataFrame({"x": [axis_x], "y": [0.0], "yend": [bar_top]}),
        color=LINE_COLOR,
        size=0.6,
        inherit_aes=False,
    )
    + geom_segment(
        aes(x="x", xend="xend", y="y", yend="y"),
        data=right_axis.assign(x=axis_x, xend=axis_x + 0.1),
        color=LINE_COLOR,
        size=0.6,
        inherit_aes=False,
    )
    + geom_text(
        aes(x="x", y="y", label="label"),
        data=right_axis.assign(x=axis_x + 0.18),
        color=LINE_COLOR,
        size=8,
        ha="left",
        inherit_aes=False,
    )
    + annotate("text", x=axis_x + 0.95, y=bar_top / 2, label=SEEING, angle=-90, color=LINE_COLOR, size=10)
    + scale_x_continuous(
        breaks=plot_df["position"].tolist(), labels=plot_df[MONTH].tolist(), limits=(0.4, axis_x + 1.1), expand=(0, 0)
    )
    + scale_y_continuous(limits=(0, bar_top), expand=(0, 0), breaks=breaks_extended(n=6))
    + labs(title=title, x=MONTH, y=OBSERVING_HOURS)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_line(color=BAR_COLOR, size=0.6),
        axis_ticks=element_blank(),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=BAR_COLOR, margin={"r": 8}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=BAR_COLOR),
        plot_title=element_text(size=12, color=INK, weight="medium"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
