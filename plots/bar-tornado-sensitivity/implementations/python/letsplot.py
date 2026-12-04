""" anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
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

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PARAMETER = "Input parameter"  # role: parameter
LOW_VALUE = "Low scenario NPV ($M)"  # role: low_value
HIGH_VALUE = "High scenario NPV ($M)"  # role: high_value
BASE_VALUE = "Base case NPV ($M)"  # role: base_value
CHANGE = "Change in NPV ($M)"  # role: extra
SCENARIO = "Scenario"  # role: extra

# Constants
LOW_LABEL = "Low scenario"
HIGH_LABEL = "High scenario"

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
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
base = df[BASE_VALUE].iloc[0]
df["total_range"] = (df[HIGH_VALUE] - df[LOW_VALUE]).abs()
df = df.sort_values("total_range", ascending=True).reset_index(drop=True)
order = df[PARAMETER].tolist()  # narrowest first, so the widest bar ends up at the top

# One bar per scenario, coloured by the scenario that produced it, wherever it falls
plot_df = pd.concat(
    [
        pd.DataFrame({PARAMETER: df[PARAMETER], CHANGE: df[LOW_VALUE] - df[BASE_VALUE], SCENARIO: LOW_LABEL}),
        pd.DataFrame({PARAMETER: df[PARAMETER], CHANGE: df[HIGH_VALUE] - df[BASE_VALUE], SCENARIO: HIGH_LABEL}),
    ],
    ignore_index=True,
)
plot_df["npv"] = [f"${v:.1f}M" for v in plot_df[CHANGE] + base]
plot_df["label"] = [f"{v:+.1f}" for v in plot_df[CHANGE]]
plot_df[PARAMETER] = pd.Categorical(plot_df[PARAMETER], categories=order, ordered=True)

# Value labels sit a clear gap beyond each bar end, on the side the bar points to
gap = plot_df[CHANGE].abs().max() * 0.035
plot_df["label_x"] = plot_df[CHANGE] + gap * plot_df[CHANGE].apply(lambda v: 1 if v >= 0 else -1)
right = plot_df[plot_df[CHANGE] >= 0]
left = plot_df[plot_df[CHANGE] < 0]

# Caption share computed from the data
top_two = df.sort_values("total_range", ascending=False)["total_range"].head(2)
share = top_two.sum() / df["total_range"].sum()
top_names = " and ".join(df.sort_values("total_range", ascending=False)[PARAMETER].head(2))

title = "NPV Sensitivity Analysis · bar-tornado-sensitivity · python · letsplot · anyplot.ai"
title_fs = max(11, round(16 * 67 / len(title)))

plot = (
    ggplot(plot_df, aes(x=CHANGE, y=PARAMETER, fill=SCENARIO))
    + geom_bar(
        stat="identity",
        width=0.7,
        position="identity",
        tooltips=layer_tooltips()
        .line(f"@{{{PARAMETER}}}")
        .line(f"@{{{SCENARIO}}}")
        .line(f"{CHANGE}: @label")
        .line("Resulting NPV: @npv"),
    )
    + geom_vline(xintercept=0, color=INK, size=1.2, linetype="solid")
    + geom_text(aes(x="label_x", label="label"), data=right, hjust=0, size=4, color=INK, fontface="bold")
    + geom_text(aes(x="label_x", label="label"), data=left, hjust=1, size=4, color=INK, fontface="bold")
    + scale_fill_manual(values=IMPRINT_PALETTE[:2], breaks=[LOW_LABEL, HIGH_LABEL])
    + scale_x_continuous(expand=[0.12, 0], format="{.1f}")
    + labs(
        x=CHANGE,
        y=PARAMETER,
        title=title,
        subtitle=f"One-at-a-time parameter variation from base case (NPV = ${base:.1f}M)",
        caption=f"{top_names} account for {share:.0%} of the total NPV swing across all parameters",
        fill="",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=title_fs, face="bold", hjust=0.5, color=INK),
        plot_subtitle=element_text(size=10, hjust=0.5, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        axis_title_x=element_text(size=12, margin=[10, 0, 0, 0], color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_blank(),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_x=element_line(color=GRID, size=0.3),
        plot_caption=element_text(size=8, color=INK_MUTED, face="italic", hjust=0.5, margin=[14, 0, 0, 0]),
        plot_margin=[20, 30, 20, 10],
    )
    + ggsize(800, 450)  # 800 × 450 × scale=4 = 3200 × 1800 px (landscape)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
