"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Created: 2026-08-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette - positive/negative reassigned via the finance
# semantic exception (profit/gain -> green, loss/down -> red); totals use the
# theme-adaptive neutral anchor so they read as part of the chart's structure.
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAR_HALF_WIDTH = 0.35

# Column constants
CATEGORY = "Step"  # role: category
VALUE = "Amount ($1K)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("steps.csv")
# First and last rows are the start and end totals, the rows between are the changes.
df = pd.DataFrame(
    {
        CATEGORY: [
            "Starting Balance",
            "Q1 Sales",
            "Operating Costs",
            "R&D Investment",
            "Tax Payment",
            "Ending Balance",
        ],
        VALUE: [1000, 450, -280, -120, -150, 900],
    }
)

# Plot
categories = df[CATEGORY].tolist()
n = len(df)
is_total = np.isin(np.arange(n), [0, n - 1])
running = df[VALUE].iloc[0] + df[VALUE].where(~is_total, 0).cumsum()
running = running.where(~is_total, df[VALUE])

bars = pd.DataFrame({"label_text": df[CATEGORY], "x_pos": np.arange(n), "total": running})
bars["start"] = np.where(is_total, 0, running - df[VALUE])
bars["end"] = np.where(is_total, df[VALUE], running)
bars["xmin"] = bars["x_pos"] - BAR_HALF_WIDTH
bars["xmax"] = bars["x_pos"] + BAR_HALF_WIDTH
bars["ymin"] = bars[["start", "end"]].min(axis=1)
bars["ymax"] = bars[["start", "end"]].max(axis=1)
bars["bar_type"] = pd.Categorical(
    np.where(is_total, "total", np.where(df[VALUE] >= 0, "positive", "negative")),
    categories=["positive", "negative", "total"],
    ordered=True,
)

# Labels: totals show their value, changes show the signed delta over the running total
bars["label"] = [f"{v:,}" if t else f"{v:+,}\n({r:,})" for v, r, t in zip(df[VALUE], running, is_total, strict=True)]
label_offset = 0.02 * bars["ymax"].max()
up = (df[VALUE] >= 0).to_numpy()
labels_up = bars[up].assign(label_y=bars["ymax"][up] + label_offset)
labels_down = bars[~up].assign(label_y=bars["ymin"][~up] - label_offset)

# Connectors bridge each bar's post-step running total to the next bar's start
connectors = pd.DataFrame(
    {
        "x_start": bars["x_pos"][:-1] + BAR_HALF_WIDTH,
        "x_end": bars["x_pos"][1:].to_numpy() - BAR_HALF_WIDTH,
        "y": running[:-1],
    }
)

colors = {"total": INK, "positive": IMPRINT_PALETTE[0], "negative": IMPRINT_PALETTE[4]}

# Title, scaled to the mandated ~67-char baseline
title = "Quarterly Financial Summary · waterfall-basic · python · plotnine · anyplot.ai"
title_fontsize = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_rect(bars, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="bar_type"), color=PAGE_BG, size=0.6)
    + geom_segment(
        connectors,
        aes(x="x_start", xend="x_end", y="y", yend="y"),
        color=INK_SOFT,
        size=0.6,
        alpha=0.5,
        linetype="dashed",
    )
    + geom_text(labels_up, aes(x="x_pos", y="label_y", label="label"), size=7, color=INK, va="bottom")
    + geom_text(labels_down, aes(x="x_pos", y="label_y", label="label"), size=7, color=INK, va="top")
    + scale_fill_manual(
        values=colors, name="Change Type", labels={"total": "Total", "positive": "Increase", "negative": "Decrease"}
    )
    + scale_x_continuous(breaks=bars["x_pos"].tolist(), labels=categories, limits=(-0.6, n - 0.4))
    + scale_y_continuous(expand=(0.08, 0, 0.14, 0))
    + labs(x="", y=VALUE, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.4, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.6),
        axis_line_y=element_line(color=INK_SOFT, size=0.6),
        axis_ticks_major=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT, angle=45, ha="right"),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, color=INK, fontweight="bold"),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_position="top",
        legend_key=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
