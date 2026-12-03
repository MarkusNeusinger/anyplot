"""anyplot.ai
box-grouped: Grouped Box Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_boxplot,
    geom_point,
    ggplot,
    ggsave,
    ggsize,
    labs,
    position_dodge,
    scale_fill_manual,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
EXPERIENCE = "Experience Level"  # role: subcategory
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)

departments = ["Engineering", "Marketing", "Sales", "Operations"]
experience_levels = ["Junior", "Mid-Level", "Senior"]

rows = []
for dept in departments:
    for exp in experience_levels:
        n = 40
        if exp == "Junior":
            base = 50 + np.random.choice([0, 5, 10])
            spread = 12
        elif exp == "Mid-Level":
            base = 60 + np.random.choice([0, 3, 6])
            spread = 10
        else:
            base = 72 + np.random.choice([0, 2, 4])
            spread = 8

        dept_offset = {"Engineering": 3, "Marketing": 0, "Sales": -2, "Operations": 1}[dept]
        values = np.random.normal(base + dept_offset, spread, n)

        if np.random.random() > 0.5:
            outlier_low = base - 3 * spread + np.random.randn(2) * 2
            outlier_high = base + 3 * spread + np.random.randn(2) * 2
            values = np.concatenate([values, outlier_low, outlier_high])

        values = np.clip(values, 0, 100)  # scores stay on the 0-100 scale

        for v in values:
            rows.append({DEPARTMENT: dept, EXPERIENCE: exp, SCORE: v})

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
# Per-group means overlaid as diamonds so the box (median/IQR) and the mean
# read as two distinct summaries instead of one flat shape per group.
means = df.groupby([DEPARTMENT, EXPERIENCE], sort=False)[SCORE].mean().reset_index()

dodge = position_dodge(width=0.7)
plot = (
    ggplot(df, aes(x=DEPARTMENT, y=SCORE, fill=EXPERIENCE))
    + geom_boxplot(
        alpha=0.85,
        outlier_size=1.3,
        outlier_alpha=0.8,
        outlier_color=INK_SOFT,
        color=INK_SOFT,
        width=0.7,
        size=0.6,
        position=dodge,
    )
    + geom_point(
        aes(x=DEPARTMENT, y=SCORE, group=EXPERIENCE),
        data=means,
        position=dodge,
        shape=18,
        size=3,
        color=ELEVATED_BG,
        inherit_aes=False,
        show_legend=False,
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + labs(title="box-grouped · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor_x=element_blank(),
        panel_grid_minor_y=element_blank(),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

# Move files from lets-plot-images to current directory
shutil.move(f"lets-plot-images/plot-{THEME}.png", f"plot-{THEME}.png")
shutil.move(f"lets-plot-images/plot-{THEME}.html", f"plot-{THEME}.html")
