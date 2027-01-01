""" anyplot.ai
bar-pareto: Pareto Chart with Cumulative Line
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import pandas as pd
from matplotlib.ticker import NullLocator
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_bar,
    geom_hline,
    geom_label,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

VITAL_COLOR = "#009E73"  # Imprint position 1 — vital few (highest-impact complaints)
CUMLINE_COLOR = "#C475FD"  # Imprint position 2 — cumulative percentage line

# Constants
THRESHOLD = 80  # the 80/20 reference line, in percent

# Columns: set these to your table's column names
CATEGORY = "Complaint Category"  # role: category
COUNT = "Complaint Count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("complaints.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Billing Error",
            "Technical Issue",
            "Account Access",
            "Product Defect",
            "Late Delivery",
            "Missing Item",
            "Price Dispute",
            "Policy Question",
            "Other",
        ],
        COUNT: [245, 198, 156, 123, 89, 67, 45, 28, 14],
    }
)

# Plot: reads only df and the constants above
CUM_SCALED = "cum_scaled"  # cumulative percent, scaled onto the count axis
CUM_LABEL = "cum_label"
GROUP = "group"
BELOW = "label_below"

df = df.sort_values(COUNT, ascending=False).reset_index(drop=True)
df[CATEGORY] = pd.Categorical(df[CATEGORY], categories=df[CATEGORY], ordered=True)

cum_pct = df[COUNT].cumsum() / df[COUNT].sum() * 100
max_count = df[COUNT].max()
scale_factor = max_count / 100
df[CUM_SCALED] = cum_pct * scale_factor
df[CUM_LABEL] = cum_pct.map(lambda v: f"{v:.0f}%")

# Vital few: every bar that starts below the threshold; the rest are the useful many
df[GROUP] = (cum_pct.shift(1, fill_value=0) < THRESHOLD).map({True: "Vital Few", False: "Useful Many"})

# A label sits above its marker, or below right when it would meet the dashed threshold line
label_gap = max_count * 0.035
threshold_y = THRESHOLD * scale_factor
df[BELOW] = (df[CUM_SCALED] < threshold_y) & (df[CUM_SCALED] + label_gap * 2.6 > threshold_y)

y_max = max_count * 1.15
title = "bar-pareto · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=CATEGORY))
    + geom_bar(aes(y=COUNT, fill=GROUP), stat="identity", width=0.7)
    + scale_fill_manual(
        values={"Vital Few": VITAL_COLOR, "Useful Many": INK_MUTED}, breaks=["Vital Few", "Useful Many"], name=""
    )
    + geom_line(aes(y=CUM_SCALED, group=1), color=CUMLINE_COLOR, size=1.2)
    + geom_point(aes(y=CUM_SCALED), color=CUMLINE_COLOR, fill=PAGE_BG, size=3, stroke=1.2)
    + geom_label(
        aes(y=CUM_SCALED, label=CUM_LABEL),
        data=df[~df[BELOW]],
        size=8,
        ha="right",
        va="bottom",
        nudge_x=0.0,
        nudge_y=label_gap,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        fontweight="bold",
    )
    + geom_label(
        aes(y=CUM_SCALED, label=CUM_LABEL),
        data=df[df[BELOW]],
        size=8,
        ha="left",
        va="top",
        nudge_x=0.03,
        nudge_y=-label_gap,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        fontweight="bold",
    )
    + geom_hline(yintercept=THRESHOLD * scale_factor, linetype="dashed", color=INK_MUTED, size=0.6)
    + annotate(
        "text",
        x=len(df) + 0.4,
        y=THRESHOLD * scale_factor + 10,
        label=f"{THRESHOLD}% threshold",
        size=8,
        color=INK_MUTED,
        ha="right",
    )
    + scale_y_continuous(name=COUNT, expand=(0, 0, 0.08, 0), limits=(0, y_max))
    + scale_x_discrete(expand=(0.05, 0.6))
    + labs(x=CATEGORY, title=title)
    + theme_minimal(base_size=10)
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 10}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 8}),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(rotation=30, ha="right"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(alpha=0.15, size=0.3, color=INK),
        axis_ticks=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        legend_position=(0.74, 0.52),
        legend_direction="vertical",
        legend_background=element_rect(fill=PAGE_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.02,
        plot_margin_right=0.13,
    )
)

# Draw to matplotlib figure, then add secondary y-axis for cumulative %
fig = plot.draw()
ax = fig.axes[0]

ax2 = ax.twinx()
ymin, ymax = ax.get_ylim()
ax2.set_ylim(ymin / scale_factor, ymax / scale_factor)
ax2.set_yticks([0, 20, 40, 60, 80, 100])
ax2.set_yticklabels([f"{t}%" for t in [0, 20, 40, 60, 80, 100]], fontsize=8, color=INK_SOFT)
ax2.tick_params(axis="y", length=0, pad=3)
ax2.set_ylabel("Cumulative Percentage", fontsize=10, color=INK, labelpad=8)
for spine in ax2.spines.values():
    spine.set_visible(False)

# Adjust layout so secondary y-axis fits within canvas without bbox_inches='tight'
ax.yaxis.set_minor_locator(NullLocator())

# Save — figure_size=(8, 4.5) dpi=400 → 3200×1800 px; no bbox_inches='tight'
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
