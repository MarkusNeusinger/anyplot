""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_col,
    geom_hline,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    position_stack,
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

# Imprint palette: all eight positions, one per cost item in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CLUSTER_GAP = 0.8  # extra space between clusters, in stack widths

# Columns: set these to your table's column names
PRODUCTION = "Production"  # role: category
LEDGER = "Ledger"  # role: group
COST_ITEM = "Cost item"  # role: component
COST = "Cost (thousand EUR)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("season_costs.csv")
productions = ["The Tempest", "Macbeth", "Twelfth Night", "Medea"]
ledgers = ["Budget", "Actual"]
cost_items = ["Cast & crew", "Sets & costumes", "Lighting & sound", "Live music", "Marketing"]
costs = {
    ("The Tempest", "Budget"): [310, 145, 60, 48, 55],
    ("The Tempest", "Actual"): [322, 171, 64, 52, 49],
    ("Macbeth", "Budget"): [265, 120, 72, 0, 50],
    ("Macbeth", "Actual"): [270, 118, 85, 0, 58],
    ("Twelfth Night", "Budget"): [240, 95, 45, 62, 40],
    ("Twelfth Night", "Actual"): [236, 102, 44, 70, 37],
    ("Medea", "Budget"): [180, 70, 55, 25, 35],
    ("Medea", "Actual"): [195, 66, 61, 31, 46],
}
df = pd.DataFrame(
    [
        {PRODUCTION: production, LEDGER: ledger, COST_ITEM: item, COST: value}
        for production in productions
        for ledger in ledgers
        for item, value in zip(cost_items, costs[(production, ledger)], strict=True)
    ]
)

# Plot: reads only df and the constants above
category_order = df[PRODUCTION].dropna().unique().tolist()
group_order = df[LEDGER].dropna().unique().tolist()
component_order = df[COST_ITEM].dropna().unique().tolist()

# Each stack gets an x position: groups side by side, a wider gap between clusters
slot = {
    (category, group): c * (len(group_order) + CLUSTER_GAP) + g
    for c, category in enumerate(category_order)
    for g, group in enumerate(group_order)
}
stack_x = pd.Series([slot.get(key) for key in zip(df[PRODUCTION], df[LEDGER], strict=True)], index=df.index)

segments = df.assign(x=stack_x)[(df[COST] > 0) & stack_x.notna()]
segments[COST_ITEM] = pd.Categorical(segments[COST_ITEM], categories=component_order)

totals = segments.groupby([PRODUCTION, LEDGER, "x"], sort=False)[COST].sum().reset_index()
totals["label"] = totals[COST].map(lambda v: f"{v:,.0f}")
top = totals[COST].max()

# Two-tier labels below the zero line: group under each stack, category centred under each cluster
stack_labels = pd.DataFrame({"x": list(slot.values()), "label": [group for _, group in slot], "y": -top * 0.055})
cluster_labels = totals.groupby(PRODUCTION, sort=False)["x"].mean().reset_index()
cluster_labels["y"] = -top * 0.12
value_breaks = [b for b in breaks_extended(n=5)((0, top)) if b >= 0]

title = "Theatre Season Costs · bar-stacked-grouped · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot(segments, aes(x="x", y=COST, fill=COST_ITEM))
    + geom_col(position=position_stack(reverse=True), width=0.9, color=PAGE_BG, size=0.35)
    + geom_text(
        aes(x="x", y=COST, label="label"),
        data=totals,
        inherit_aes=False,
        va="bottom",
        nudge_y=top * 0.015,
        size=7.5,
        color=INK_SOFT,
    )
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5)
    + geom_text(
        aes(x="x", y="y", label="label"), data=stack_labels, inherit_aes=False, va="baseline", size=9, color=INK
    )
    + geom_text(
        aes(x="x", y="y", label=PRODUCTION),
        data=cluster_labels,
        inherit_aes=False,
        va="baseline",
        size=9.5,
        fontweight="bold",
        color=INK,
    )
    + scale_x_continuous(expand=(0, 0.6))
    + scale_y_continuous(limits=(-top * 0.15, top * 1.08), breaks=value_breaks, expand=(0, 0))
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=component_order)
    + guides(fill=guide_legend(reverse=True))
    + labs(title=title, x=f"{LEDGER} within each {PRODUCTION.lower()}", y=COST, fill=COST_ITEM)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_ticks=element_blank(),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_blank(),
        plot_title=element_text(size=title_size, color=INK, weight="medium"),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
