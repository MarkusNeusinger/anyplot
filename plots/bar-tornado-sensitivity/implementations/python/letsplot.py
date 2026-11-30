"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import math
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
    geom_text,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception for a financial gain/loss reading: high scenario = Imprint green, low = Imprint matte red
COLOR_HIGH = IMPRINT_PALETTE[0]
COLOR_LOW = IMPRINT_PALETTE[4]

# Constants
SCENARIO_NAMES = ["Low scenario", "High scenario"]  # legend labels, low first

# Columns: set these to your table's column names
PARAMETER = "Input parameter"  # role: parameter
LOW_VALUE = "Low-scenario NPV ($M)"  # role: low_value
HIGH_VALUE = "High-scenario NPV ($M)"  # role: high_value
BASE_VALUE = "Base-case NPV ($M)"  # role: base_value
CHANGE = "Change in NPV ($M)"  # role: extra
SCENARIO = "Scenario"  # role: extra
LABEL = "Label"  # role: extra
LABEL_X = "Label position"  # role: extra
RESULT = "Resulting NPV"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
# NPV sensitivity of a capital investment, one input varied at a time
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Material Cost",
            "Labor Cost",
            "Sales Volume",
            "Tax Rate",
            "Salvage Value",
            "Operating Expenses",
            "Inflation Rate",
            "Capacity Utilization",
        ],
        LOW_VALUE: [16.8, 8.2, 14.9, 13.8, 9.1, 14.2, 11.6, 13.9, 13.4, 10.8],
        HIGH_VALUE: [9.1, 17.3, 10.4, 11.0, 16.2, 10.9, 13.5, 11.2, 11.7, 14.1],
        BASE_VALUE: [12.5] * 10,
    }
)

# Plot: reads only df and the constants above
# Sort by total range, widest bar at the top (the first category of a lets-plot axis sits at the bottom)
spread = (df[HIGH_VALUE] - df[LOW_VALUE]).abs()
param_order = df.loc[spread.sort_values(ascending=True, kind="stable").index, PARAMETER].dropna().tolist()
base = df[BASE_VALUE].iloc[0]

# One bar per scenario and parameter, running from the base case to that scenario's result
rows = []
for scenario, column in zip(SCENARIO_NAMES, [LOW_VALUE, HIGH_VALUE], strict=True):
    part = pd.DataFrame({PARAMETER: df[PARAMETER], SCENARIO: scenario, RESULT: df[column]})
    part[CHANGE] = df[column] - df[BASE_VALUE]
    rows.append(part)
long_df = pd.concat(rows, ignore_index=True)
long_df[PARAMETER] = pd.Categorical(long_df[PARAMETER], categories=param_order, ordered=True)
long_df[LABEL] = long_df[CHANGE].map(lambda v: f"{v:+.1f}")
long_df[RESULT] = long_df[RESULT].map(lambda v: f"${v:.1f}M")

# Value labels sit just outside each bar end
extent = math.ceil(long_df[CHANGE].abs().max())
offset = 0.04 * extent
long_df[LABEL_X] = long_df[CHANGE] + offset * long_df[CHANGE].map(lambda v: 1 if v >= 0 else -1)
left = long_df[long_df[CHANGE] < 0]
right = long_df[long_df[CHANGE] >= 0]

# Caption: the three widest bars' share of the summed ranges, computed from df
top3 = spread.sort_values(ascending=False, kind="stable").head(3)
top3_names = df.loc[top3.index, PARAMETER].tolist()
top3_share = top3.sum() / spread.sum()
caption = f"{', '.join(top3_names[:-1])} and {top3_names[-1]} account for {top3_share:.0%} of the total NPV swing"

# Title scaled for its length (default 16, floor 11)
TITLE = "NPV Sensitivity Analysis · bar-tornado-sensitivity · python · letsplot · anyplot.ai"
title_fs = max(11, round(16 * 67 / len(TITLE)))

plot = (
    ggplot(long_df, aes(x=CHANGE, y=PARAMETER, fill=SCENARIO))
    + geom_bar(
        stat="identity",
        width=0.7,
        alpha=0.92,
        color=PAGE_BG,
        size=0.3,
        position="identity",
        tooltips=layer_tooltips()
        .line(f"@{{{PARAMETER}}}")
        .line(f"Scenario: @{{{SCENARIO}}}")
        .line(f"NPV change: @{{{LABEL}}} $M")
        .line(f"Resulting NPV: @{{{RESULT}}}"),
    )
    + geom_vline(xintercept=0, color=INK, size=1.4, linetype="solid")
    + geom_text(aes(x=LABEL_X, label=LABEL), data=left, hjust=1, size=5, color=INK, fontface="bold")
    + geom_text(aes(x=LABEL_X, label=LABEL), data=right, hjust=0, size=5, color=INK, fontface="bold")
    + scale_fill_manual(values=[COLOR_LOW, COLOR_HIGH], breaks=SCENARIO_NAMES)
    + scale_x_continuous(expand=[0.18, 0], format="{.1f}", breaks=list(range(-extent, extent + 1)))
    + labs(
        x=CHANGE,
        y=PARAMETER,
        title=TITLE,
        subtitle=f"One-at-a-time parameter variation from the base case (NPV = ${base:.1f}M)",
        caption=caption,
        fill="",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=title_fs, face="bold", hjust=0.5, color=INK),
        plot_subtitle=element_text(size=10, hjust=0.5, color=INK_SOFT),
        axis_title_x=element_text(size=12, margin=[10, 0, 0, 0], color=INK),
        axis_title_y=element_text(size=12, color=INK),
        axis_text_x=element_text(size=10, color=INK_SOFT),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_blank(),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        plot_caption=element_text(size=9, color=INK_MUTED, face="italic", hjust=0.5, margin=[12, 0, 0, 0]),
        plot_margin=[20, 30, 20, 10],
    )
    + ggsize(800, 450)  # 800 × 450 × scale=4 = 3200 × 1800 px (landscape)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
