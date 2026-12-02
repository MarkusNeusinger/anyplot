"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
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
    geom_point,
    geom_segment,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
DEPARTMENT = "Department"  # role: category
BEFORE = "Before"  # role: start_value
AFTER = "After"  # role: end_value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "Marketing",
            "Sales",
            "Customer Support",
            "HR",
            "Finance",
            "Operations",
            "Product",
            "Legal",
            "R&D",
        ],
        BEFORE: [62, 58, 71, 55, 68, 64, 72, 73, 66, 61],
        AFTER: [78, 72, 85, 80, 81, 70, 65, 88, 67, 75],
    }
)

# Plot
SCORE = "Satisfaction Score"
PERIOD = "Period"

# Sort by change so the largest gain sits at the top
df = df.assign(change=df[AFTER] - df[BEFORE]).sort_values("change").reset_index(drop=True)
points = df.melt(id_vars=[DEPARTMENT, "change"], value_vars=[BEFORE, AFTER], var_name=PERIOD, value_name=SCORE)
points[PERIOD] = pd.Categorical(points[PERIOD], categories=[BEFORE, AFTER])

low, high = points[SCORE].min(), points[SCORE].max()
margin = (high - low) * 0.08

# Scale title fontsize for longer-than-baseline title (floor: 11px)
title = "Employee Satisfaction · dumbbell-basic · python · letsplot · anyplot.ai"
n = len(title)
title_size = max(11, round(16 * 67 / n)) if n > 67 else 16

plot = (
    ggplot()
    + geom_segment(
        data=df, mapping=aes(x=BEFORE, xend=AFTER, y=DEPARTMENT, yend=DEPARTMENT), color=INK_SOFT, size=1.0, alpha=0.55
    )
    + geom_point(
        data=points,
        mapping=aes(x=SCORE, y=DEPARTMENT, color=PERIOD),
        size=5,
        tooltips=layer_tooltips().line(f"@{DEPARTMENT}").line(f"@{PERIOD}: @{{{SCORE}}}"),
    )
    + scale_color_manual(values=IMPRINT_PALETTE[:2], name=PERIOD)
    + scale_x_continuous(limits=[low - margin, high + margin])
    + labs(x=SCORE, y=DEPARTMENT, title=title)
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_grid_major_x=element_line(color=RULE, size=0.3),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_blank(),
        panel_grid_minor_y=element_blank(),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, hjust=0.5),
        legend_title=element_text(size=10, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position=[0.92, 0.2],
        legend_justification=[1, 0],
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
