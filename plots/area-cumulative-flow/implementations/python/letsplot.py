""" anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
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
    geom_area,
    geom_label,
    geom_line,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_datetime,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (categorical, canonical order) — position 1 always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# A production line's stage-by-stage cumulative item counts (manufacturing CFD), long format, stages in workflow order
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-04-01", periods=n_days, freq="D")
stages = ["Raw Materials", "Machining", "Assembly", "Quality Check", "Shipped"]
base_capacity = [None, 19, 15, 11, 8]  # daily throughput ceiling per downstream stage

daily_intake = np.random.randint(15, 26, size=n_days)
cumulative = np.zeros((len(stages), n_days))
cumulative[0] = np.cumsum(daily_intake)

# Assembly gets a temporary weekend-shift surge (days 50-70) that lifts its
# capacity above Machining's steady output, letting it drain the queue of
# Machining-finished items faster than Machining refills it -- the visible
# Machining band (between the Assembly and Machining curves) narrows during
# that window, covering both the widening- and narrowing-band behaviors.
for stage_idx in range(1, len(stages)):
    capacity = np.full(n_days, base_capacity[stage_idx], dtype=float)
    if stages[stage_idx] == "Assembly":
        capacity[50:70] = 30
    upstream = cumulative[stage_idx - 1]
    processed = 0.0
    for day in range(n_days):
        processed += min(upstream[day] - processed, capacity[day])
        cumulative[stage_idx, day] = processed

df = pd.DataFrame({DATE: np.tile(dates, len(stages)), STAGE: np.repeat(stages, n_days), COUNT: cumulative.flatten()})

# Plot: reads only df and the constants above
stage_order = list(df[STAGE].unique())  # workflow order, earliest stage first
n_stages = len(stage_order)

# geom_area(position='identity') stacks layers by *factor level* order: the first
# level renders in front, the last level renders behind. The smallest (latest-stage)
# curve must be the first level so it sits in front, and the largest (earliest-stage)
# curve must be the last level so it sits behind and shows through as the top band.
df[STAGE] = pd.Categorical(df[STAGE], categories=stage_order[::-1], ordered=True)

# Call out the widest moment of the first processing stage, the one fed straight from intake.
callout = []
if n_stages >= 3:
    table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, observed=False)[stage_order]
    peak_stage, next_stage = stage_order[1], stage_order[2]
    peak_date = (table[peak_stage] - table[next_stage]).idxmax()
    peak_label = pd.DataFrame(
        {
            DATE: [peak_date],
            COUNT: [(table.loc[peak_date, peak_stage] + table.loc[peak_date, next_stage]) / 2],
            "label": [f"{peak_stage} congestion peak"],
        }
    )
    callout = [
        geom_label(
            aes(x=DATE, y=COUNT, label="label"),
            data=peak_label,
            inherit_aes=False,
            color=INK,
            fill=ELEVATED_BG,
            size=3.5,
            label_padding=0.3,
        )
    ]

stage_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_stages)]
plot = (
    ggplot(df, aes(x=DATE, y=COUNT, fill=STAGE))
    + geom_area(position="identity", color=PAGE_BG, size=0.6)
    + geom_line(aes(color=STAGE), position="identity", size=0.9, show_legend=False)
    + scale_fill_manual(values=stage_colors, breaks=stage_order, name=STAGE)
    + scale_color_manual(values=stage_colors, breaks=stage_order)
    + scale_x_datetime(format="%b %d")
    + labs(x=DATE, y=COUNT)
    + ggtitle("area-cumulative-flow · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
)
for layer in callout:
    plot += layer

# Style — theme-adaptive chrome (see prompts/library/letsplot.md)
plot = (
    plot
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=RULE, size=0.3),
        panel_border=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line_x=element_line(color=INK_SOFT),
        axis_line_y=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=16),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position="right",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
