"""anyplot.ai
scatter-basic: Basic Scatter Plot
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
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
    geom_point,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
STUDY_HOURS = "Study Hours per Day"  # role: x
EXAM_SCORE = "Exam Score (points)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
study_hours = np.random.uniform(1.0, 10.0, 180)
exam_scores = np.clip(study_hours * 6.8 + np.random.normal(0, 7.5, 180) + 28, 30, 105)
df = pd.DataFrame({STUDY_HOURS: study_hours, EXAM_SCORE: exam_scores})

# Plot
plot = (
    ggplot(df, aes(x=STUDY_HOURS, y=EXAM_SCORE))
    + geom_point(
        shape=21,
        fill=BRAND,
        color=PAGE_BG,
        size=2.5,
        alpha=0.75,
        stroke=0.8,
        tooltips=layer_tooltips().line(f"Study Hours: @{{{STUDY_HOURS}}} h").line(f"Exam Score: @{{{EXAM_SCORE}}} pts"),
    )
    + labs(title="scatter-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.4),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        axis_ticks=element_blank(),
        plot_title=element_text(size=16, color=INK, face="bold"),
    )
)

# Save — ggsize(800, 450) × scale=4 → 3200 × 1800 px
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
