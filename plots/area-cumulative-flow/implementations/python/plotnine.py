"""anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: plotnine 0.15.8 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os
import sys


# Remove current directory from sys.path to avoid shadowing the plotnine package
_here = os.path.dirname(os.path.abspath(__file__))
_cleaned = [p for p in sys.path if os.path.abspath(p) != _here]
sys.path.clear()
sys.path.extend(_cleaned)

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
)
from plotnine.coords import coord_cartesian


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# One row per date and stage; the stages run in workflow order, earliest first.
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-01", periods=n_days)
t = np.arange(n_days)

# Throughput ramps as the team finds its rhythm (~90 items completed over 90 days)
throughput = (0.4 + 0.013 * t + np.random.randn(n_days) * 0.2).clip(0.1)
cum_done = np.maximum.accumulate(np.round(np.cumsum(throughput)).astype(int))

# WIP per stage: Development is the bottleneck (widest band)
testing_wip = (7 + 2 * np.sin(t / 25) + np.random.randn(n_days) * 1.0).clip(3).round().astype(int)
dev_wip = (13 + 4 * np.sin(t / 20) + np.random.randn(n_days) * 1.5).clip(6).round().astype(int)
analysis_wip = (5 + np.random.randn(n_days) * 1.0).clip(2).round().astype(int)
backlog_wip = (20 - 0.05 * t + np.random.randn(n_days) * 2.0).clip(8).round().astype(int)

# Cumulative count that has entered or passed each stage (monotonically non-decreasing)
cum_testing = np.maximum.accumulate(cum_done + testing_wip)
cum_dev = np.maximum.accumulate(cum_testing + dev_wip)
cum_analysis = np.maximum.accumulate(cum_dev + analysis_wip)
cum_backlog = np.maximum.accumulate(cum_analysis + backlog_wip)

counts = {
    "Backlog": cum_backlog,
    "Analysis": cum_analysis,
    "Development": cum_dev,
    "Testing": cum_testing,
    "Done": cum_done,
}
df = pd.concat(
    [pd.DataFrame({DATE: dates, STAGE: stage, COUNT: values}) for stage, values in counts.items()], ignore_index=True
)

# Plot
# Band thickness = items currently in the stage = its cumulative count minus the next stage's
stages = df[STAGE].unique().tolist()
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)[stages]
bands = table - table.shift(-1, axis=1).fillna(0)
bands_long = bands.reset_index().melt(id_vars=DATE, var_name=STAGE, value_name=COUNT)
# plotnine stacks the LAST factor level at the bottom: Done last puts it at the base
bands_long[STAGE] = pd.Categorical(bands_long[STAGE], categories=stages, ordered=True)

# Imprint positions run from the bottom band up: the last stage gets the brand green
stage_colors = dict(zip(reversed(stages), IMPRINT_PALETTE, strict=False))
y_top = float(table.to_numpy().max()) * 1.06

title = "area-cumulative-flow · python · plotnine · anyplot.ai"

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=INK_SOFT, size=0.3, alpha=0.20),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    # L-shaped frame: bottom x-axis line and left y-axis line only
    axis_line_x=element_line(color=INK_SOFT),
    axis_line_y=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=12, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=8),
    # Slightly larger legend title for visual hierarchy within the legend
    legend_title=element_text(color=INK, size=9, face="bold"),
    legend_position="right",
    # Tight breathing room between plot area and legend — avoids the excess
    # right-side whitespace flagged in the previous review
    legend_box_spacing=0.02,
    plot_margin=0.02,
)

plot = (
    ggplot(bands_long, aes(x=DATE, y=COUNT, fill=STAGE))
    # outline_type="full" closes each band's own polygon border, not just the upper edge
    + geom_area(position="stack", alpha=0.88, color=PAGE_BG, size=0.3, outline_type="full")
    + scale_fill_manual(values=stage_colors, limits=stages)
    # date axis hugs the data range, no leading or trailing padding
    + scale_x_datetime(date_labels="%b %d", date_breaks="2 weeks", expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(ylim=(0, y_top), expand=False)
    + labs(x=DATE, y=COUNT, fill=STAGE, title=title)
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
