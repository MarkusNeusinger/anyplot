"""anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_smooth,
    ggplot,
    ggsave,
    labs,
    theme,
    theme_minimal,
)
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"  # Imprint position 1 — scatter points
ACCENT = "#C475FD"  # Imprint position 2 — regression line + CI band

# Columns: set these to your table's column names
STUDY_HOURS = "Study Hours"  # role: x
EXAM_SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
n_points = 80
study_hours = np.random.uniform(1, 10, n_points)
exam_score = np.clip(45 + 5 * study_hours + np.random.normal(0, 6, n_points), 0, 100)
df = pd.DataFrame({STUDY_HOURS: study_hours, EXAM_SCORE: exam_score})

# Plot
# Regression statistics for the annotation
slope, intercept, r_value, _, _ = stats.linregress(df[STUDY_HOURS], df[EXAM_SCORE])
annotation_text = f"y = {slope:.2f}x + {intercept:.2f}\nR² = {r_value**2:.3f}"
label_x = df[STUDY_HOURS].min() + 0.1 * (df[STUDY_HOURS].max() - df[STUDY_HOURS].min())

# Title — mandated format, length within the 67-char baseline so fontsize stays at default
title = "scatter-regression-linear · python · plotnine · anyplot.ai"
title_fontsize = round(12 * (67 / len(title) if len(title) > 67 else 1.0))

plot = (
    ggplot(df, aes(x=STUDY_HOURS, y=EXAM_SCORE))
    + geom_point(size=3.0, stroke=0.6, alpha=0.70, fill=BRAND, color="white")
    + geom_smooth(method="lm", se=True, color=ACCENT, fill=ACCENT, alpha=0.25, size=1.2)
    + annotate(
        "label",
        x=label_x,
        y=df[EXAM_SCORE].max(),
        label=annotation_text,
        ha="left",
        va="top",
        size=5,
        fontweight="bold",
        color=INK,
        fill=ELEVATED_BG,
        boxcolor=INK_SOFT,
        label_padding=0.4,
    )
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.08),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.04),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, color=INK, weight="bold"),
        text=element_text(size=7, color=INK),
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, verbose=False)
