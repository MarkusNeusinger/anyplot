"""anyplot.ai
shap-summary: SHAP Summary Plot
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_vline,
    ggplot,
    ggsave,
    labs,
    scale_color_gradient2,
    scale_y_discrete,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: diverging marks ramp, low = blue, high = red, grey midpoint that keeps 3:1 on the page
DIV_LOW = "#4467A3"
DIV_HIGH = "#AE3030"
DIV_MID_MARKS = "#6B6A63" if THEME == "light" else "#686762"

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature_names
SHAP_VALUE = "SHAP value (impact on prediction)"  # role: shap_values
FEATURE_VALUE = "Feature value (low → high)"  # role: feature_values

# Data: replace this block with your own long table, one row per sample and feature
np.random.seed(42)
n_samples = 250
names = [
    "Radius",
    "Texture",
    "Perimeter",
    "Area",
    "Smoothness",
    "Compactness",
    "Concavity",
    "Concave Points",
    "Symmetry",
    "Fractal Dimension",
    "Gray Mean",
    "Gray Std",
    "Radius SE",
    "Texture SE",
    "Perimeter SE",
]
feature_values = np.random.uniform(0, 1, (n_samples, len(names)))
# The SHAP value follows the feature value with a per-feature direction and strength, plus noise
slope = np.random.uniform(1.0, 7.0, len(names)) * np.random.choice([-1, 1], len(names))
noise = np.random.normal(0, np.random.uniform(0.3, 1.0, len(names)), (n_samples, len(names)))
shap_values = slope * (feature_values - 0.5) + noise
df = pd.DataFrame(
    {FEATURE: np.tile(names, n_samples), SHAP_VALUE: shap_values.ravel(), FEATURE_VALUE: feature_values.ravel()}
)

# Plot: reads only df and the constants above
importance = df[SHAP_VALUE].abs().groupby(df[FEATURE]).mean().sort_values(ascending=False)
mid_value = (df[FEATURE_VALUE].min() + df[FEATURE_VALUE].max()) / 2

plot = (
    ggplot(df, aes(x=SHAP_VALUE, y=FEATURE, color=FEATURE_VALUE))
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.5, alpha=0.7)
    + geom_point(size=1.5, alpha=0.7, stroke=0)
    + scale_y_discrete(limits=importance.index[::-1].tolist())
    + scale_color_gradient2(low=DIV_LOW, mid=DIV_MID_MARKS, high=DIV_HIGH, midpoint=mid_value)
    + labs(title="shap-summary · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5)
