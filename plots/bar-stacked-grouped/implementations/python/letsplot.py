""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import math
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
    geom_bar,
    geom_hline,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CLUSTER_GAP = 1.0  # extra space between clusters, in stack widths
STACK_WIDTH = 0.92  # stacks of one cluster nearly touch

# Columns: set these to your table's column names
ROOM = "Room"  # role: category
STAGE = "Cost stage"  # role: group
COST_TYPE = "Cost type"  # role: component
SPEND = "Spending (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("renovation.csv")
rooms = ["Kitchen", "Bathroom", "Living room", "Bedroom"]
stages = ["Budget", "Quote", "Actual"]
cost_types = ["Materials", "Labour", "Fixtures", "Permits & design"]
costs = {
    "Kitchen": [[14.0, 10.0, 8.0, 2.0], [15.5, 11.0, 8.5, 2.0], [17.0, 12.5, 9.2, 2.4]],
    "Bathroom": [[7.0, 6.0, 5.0, 1.0], [7.5, 6.8, 5.5, 1.2], [8.4, 7.9, 5.1, 1.2]],
    "Living room": [[5.0, 4.0, 1.5, 0.5], [5.4, 3.8, 1.6, 0.5], [5.1, 4.2, 2.0, 0.5]],
    "Bedroom": [[3.0, 2.5, 1.0, 0.0], [3.2, 2.4, 1.1, 0.0], [2.9, 2.6, 1.2, 0.0]],
}
df = pd.DataFrame(
    [
        {ROOM: room, STAGE: stage, COST_TYPE: cost_type, SPEND: costs[room][s][c]}
        for room in rooms
        for s, stage in enumerate(stages)
        for c, cost_type in enumerate(cost_types)
    ]
)

# Plot: reads only df and the constants above
room_order = list(dict.fromkeys(df[ROOM].dropna()))
stage_order = list(dict.fromkeys(df[STAGE].dropna()))
type_order = list(dict.fromkeys(df[COST_TYPE].dropna()))
n_stages = len(stage_order)

# Each stack gets its own x position; clusters are separated by CLUSTER_GAP
plot_df = df.copy()
plot_df["x"] = plot_df[ROOM].map({r: i for i, r in enumerate(room_order)}) * (n_stages + CLUSTER_GAP) + plot_df[
    STAGE
].map({s: j for j, s in enumerate(stage_order)})
plot_df[COST_TYPE] = pd.Categorical(plot_df[COST_TYPE], categories=type_order, ordered=True)
plot_df = plot_df.sort_values(["x", COST_TYPE], ascending=[True, False])
plot_df[COST_TYPE] = plot_df[COST_TYPE].astype(str)

# Totals are the sums of the segments
totals = plot_df.groupby(["x", ROOM, STAGE], sort=False)[SPEND].sum(min_count=1).reset_index()
top = np.nanmax(totals[SPEND])
totals["label"] = totals[SPEND].map(lambda v: f"{v:.1f}" if math.isfinite(v) else "")

# Two label tiers below the zero baseline: the group under each stack, the category under each cluster
group_tier = -0.045 * top
room_tier = -0.12 * top
stage_labels = totals[["x", STAGE]].drop_duplicates().assign(y=group_tier)
room_labels = totals.groupby(ROOM, sort=False)["x"].mean().reset_index().assign(y=room_tier)

# A 1-2-5 step for the value axis, ticks only at zero and above
raw_step = top / 6
magnitude = 10 ** math.floor(math.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
y_breaks = [float(b) for b in np.arange(0, top * 1.12, step)]

title = "Home Renovation Spending · bar-stacked-grouped · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

plot = (
    ggplot(plot_df, aes(x="x", y=SPEND, fill=COST_TYPE))
    + geom_bar(
        stat="identity",
        position="stack",
        width=STACK_WIDTH,
        color=PAGE_BG,
        size=0.4,
        tooltips=layer_tooltips().title(f"@{{{ROOM}}} · @{{{STAGE}}}").line(f"@{{{COST_TYPE}}}: @{{{SPEND}}}"),
    )
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.6)
    + geom_text(
        aes(x="x", y=SPEND, label="label"),
        data=totals,
        inherit_aes=False,
        vjust=0,
        nudge_y=0.012 * top,
        size=4.6,
        color=INK_SOFT,
    )
    + geom_text(aes(x="x", y="y", label=STAGE), data=stage_labels, inherit_aes=False, size=5, color=INK_SOFT)
    + geom_text(
        aes(x="x", y="y", label=ROOM), data=room_labels, inherit_aes=False, size=6.2, fontface="bold", color=INK
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=type_order, name=COST_TYPE)
    + scale_y_continuous(name=SPEND, breaks=y_breaks, limits=[room_tier * 1.35, top * 1.1], expand=[0, 0])
    + scale_x_continuous(expand=[0, 0.6])
    + labs(title=title, x=f"{ROOM} and {STAGE.lower()}")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        axis_text_x=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text_y=element_text(color=INK_SOFT, size=10),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position="right",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
