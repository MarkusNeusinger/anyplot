""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os
import sys


# Prevent script directory from shadowing the plotnine package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BEFORE = "Before"  # role: start_value
AFTER = "After"  # role: end_value

# Data: employee satisfaction before and after policy changes; replace with e.g. df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering", "Marketing", "Sales", "HR", "Finance", "Operations", "Customer Support", "Product"],
        BEFORE: [65, 58, 72, 45, 68, 52, 40, 75],
        AFTER: [82, 71, 78, 73, 75, 68, 62, 88],
    }
)

# Plot: reads only df and the constants above
df_segments = df.assign(diff=df[AFTER] - df[BEFORE], label_x=(df[BEFORE] + df[AFTER]) / 2).sort_values(
    "diff", kind="stable"
)
df_segments["label"] = df_segments["diff"].map(lambda d: f"{d:+.0f}")
order = df_segments[DEPARTMENT].tolist()
df_segments[DEPARTMENT] = pd.Categorical(df_segments[DEPARTMENT], categories=order, ordered=True)

df_points = df_segments.melt(id_vars=DEPARTMENT, value_vars=[BEFORE, AFTER], var_name="period", value_name="value")
df_points["period"] = pd.Categorical(df_points["period"], categories=[BEFORE, AFTER], ordered=True)

axis_lo = int(df[[BEFORE, AFTER]].min().min() // 10 * 10 - 10)
axis_hi = int(-(-df[[BEFORE, AFTER]].max().max() // 10) * 10 + 10)

plot = (
    ggplot()
    + geom_segment(
        aes(x=BEFORE, xend=AFTER, y=DEPARTMENT, yend=DEPARTMENT), data=df_segments, color=INK_SOFT, size=0.8, alpha=0.5
    )
    + geom_point(aes(x="value", y=DEPARTMENT, color="period"), data=df_points, size=4.0)
    + geom_text(aes(x="label_x", y=DEPARTMENT, label="label"), data=df_segments, color=INK_MUTED, size=6.5, nudge_y=0.3)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=[BEFORE, AFTER])
    + scale_x_continuous(limits=(axis_lo, axis_hi), breaks=list(range(axis_lo, axis_hi + 1, 10)))
    + labs(
        x="Satisfaction Score",
        y=DEPARTMENT,
        title="Employee Satisfaction · dumbbell-basic · python · plotnine · anyplot.ai",
        color="",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(color=INK),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_position="right",
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
