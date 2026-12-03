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
    annotate,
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

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
ITEMS = "Cumulative Items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# (one row per date and stage, ordered with the earliest workflow stage first;
# the value is the band thickness, i.e. the items in that stage, with Done as the cumulative total)
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-01", periods=n_days)
t = np.arange(n_days)

# Throughput ramps as the team finds its rhythm (~90 items completed over 90 days)
throughput = (0.4 + 0.013 * t + np.random.randn(n_days) * 0.2).clip(0.1)
cum_done = np.round(np.cumsum(throughput)).astype(int)
cum_done = np.maximum.accumulate(cum_done)

# WIP per stage: Development is the bottleneck (widest in-flight band)
testing_wip = (7 + 2 * np.sin(t / 25) + np.random.randn(n_days) * 1.0).clip(3).round().astype(int)
dev_wip = (13 + 4 * np.sin(t / 20) + np.random.randn(n_days) * 1.5).clip(6).round().astype(int)
analysis_wip = (5 + np.random.randn(n_days) * 1.0).clip(2).round().astype(int)
backlog_wip = (20 - 0.05 * t + np.random.randn(n_days) * 2.0).clip(8).round().astype(int)

# Cumulative boundary lines (monotonically non-decreasing)
cum_testing = np.maximum.accumulate(cum_done + testing_wip)
cum_dev = np.maximum.accumulate(cum_testing + dev_wip)
cum_analysis = np.maximum.accumulate(cum_dev + analysis_wip)
cum_backlog = np.maximum.accumulate(cum_analysis + backlog_wip)

# Band thickness per stage, earliest stage first (it is drawn on top)
bands = {
    "Backlog": cum_backlog - cum_analysis,
    "Analysis": cum_analysis - cum_dev,
    "Development": cum_dev - cum_testing,
    "Testing": cum_testing - cum_done,
    "Done": cum_done,
}
df = pd.concat(
    [pd.DataFrame({DATE: dates, STAGE: stage, ITEMS: wip}) for stage, wip in bands.items()], ignore_index=True
)

# Plot: reads only df and the constants above
# plotnine stacks geom_area with the LAST factor level at the bottom, so the data's
# order (earliest stage first) puts Done at the bottom, as the spec asks.
stages = df[STAGE].dropna().unique().tolist()
df[STAGE] = pd.Categorical(df[STAGE], categories=stages, ordered=True)
table = df.pivot(index=DATE, columns=STAGE, values=ITEMS)[stages]

# Colors run bottom to top through the Imprint positions: Done green = complete, Backlog red = pending
stage_colors = dict(zip(reversed(stages), IMPRINT_PALETTE, strict=False))

# Bottleneck callout: the widest in-flight stage (between intake and Done), around its peak
# thickness, so the highlight box hugs the whole widening span.
in_flight = table[stages[1:-1] or stages[:-1] or stages]
bottleneck = in_flight.max().idxmax()
peak_date = in_flight[bottleneck].idxmax()
peak_wip = int(in_flight[bottleneck].max())
window = pd.Timedelta(days=12)
in_window = (table.index >= peak_date - window) & (table.index <= peak_date + window)
box_pad = 3
below = table[stages[stages.index(bottleneck) + 1 :]].sum(axis=1)
box_xmin, box_xmax = table.index[in_window].min(), table.index[in_window].max()
box_ymin = max(0.0, float(below[in_window].min()) - box_pad)
box_ymax = float((below + table[bottleneck])[in_window].max()) + box_pad
y_annot = float(below[peak_date] + table.loc[peak_date, bottleneck] / 2)

# A touch of headroom above the stack top, computed from the data
y_top = float(table.sum(axis=1).max()) * 1.06

# Title: canonical format, well under the 67-char baseline so no fontsize scaling is needed
title = "area-cumulative-flow · python · plotnine · anyplot.ai"

# Style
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
    ggplot(df, aes(x=DATE, y=ITEMS, fill=STAGE))
    # outline_type="full" closes each band's own polygon border (not just the
    # upper edge), a deliberate refinement over the geom_area default
    + geom_area(position="stack", alpha=0.88, color=PAGE_BG, size=0.3, outline_type="full")
    + scale_fill_manual(values=stage_colors)
    # date axis hugs the data range — no leading/trailing padding
    + scale_x_datetime(date_labels="%b %d", date_breaks="2 weeks", expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    # Fine-tuned view window (vs. relying on scale expansion alone) so the
    # bottleneck highlight box below always has clean headroom above it
    + coord_cartesian(ylim=(0, y_top), expand=False)
    + labs(title=title)
    # Dashed callout box makes the widening Development band unmissable at a
    # glance, instead of relying solely on the text label to carry the insight
    + annotate(
        "rect",
        xmin=box_xmin,
        xmax=box_xmax,
        ymin=box_ymin,
        ymax=box_ymax,
        fill=None,
        color=INK,
        linetype="dashed",
        size=0.7,
        alpha=0.85,
    )
    + annotate(
        "text",
        x=peak_date,
        y=y_annot,
        label=f"{bottleneck} bottleneck\nPeak WIP: {peak_wip}",
        color="#FFFFFF",
        size=7,
        ha="center",
        va="center",
        fontweight="bold",
    )
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
