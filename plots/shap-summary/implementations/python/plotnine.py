""" anyplot.ai
shap-summary: SHAP Summary Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-01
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
    position_jitter,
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for marks: blue (low) through a grey that keeps 3:1 on the page to red (high)
LOW_COLOR = IMPRINT_PALETTE[2]
HIGH_COLOR = IMPRINT_PALETTE[4]
MID_COLOR = "#6B6A63" if THEME == "light" else "#686762"

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature_names
SHAP = "SHAP value (impact on prediction)"  # role: shap_values
FEATURE_VALUE = "Feature value"  # role: feature_values

# Data: replace this block with your own table, for example df = pd.read_csv("shap_values.csv")
rng = np.random.default_rng(42)
n_samples = 250
# name: (effect strength, shape of the feature distribution)
effects = {
    "Radius": (2.6, (2, 2), (7, 28)),
    "Texture": (-1.2, (2, 3), (9, 40)),
    "Perimeter": (2.2, (3, 2), (43, 190)),
    "Area": (3.4, (2, 2), (140, 2500)),
    "Smoothness": (-0.6, (2, 2), (0.05, 0.16)),
    "Compactness": (1.0, (1, 3), (0.02, 0.35)),
    "Concavity": (2.0, (2, 4), (0.0, 0.43)),
    "Concave Points": (4.2, (2, 3), (0.0, 0.2)),
    "Symmetry": (-0.5, (2, 2), (0.11, 0.3)),
    "Fractal Dimension": (0.4, (2, 2), (0.05, 0.1)),
    "Gray Mean": (-1.6, (3, 2), (40, 200)),
    "Gray Std": (0.8, (2, 3), (5, 60)),
    "Radius SE": (1.4, (1, 4), (0.1, 2.9)),
    "Texture SE": (-0.9, (2, 2), (0.4, 4.9)),
    "Perimeter SE": (0.6, (1, 3), (0.8, 22)),
}
frames = []
for name, (strength, (a, b), (low, high)) in effects.items():
    value = rng.beta(a, b, n_samples)
    # SHAP value grows with the feature value (sign and size set by the strength), plus sample noise
    shap = strength * (value - value.mean()) + rng.normal(0, 0.25 + 0.12 * abs(strength), n_samples)
    frames.append(pd.DataFrame({FEATURE: name, SHAP: shap, FEATURE_VALUE: low + value * (high - low)}))
df = pd.concat(frames, ignore_index=True)

# Plot
# Color position: each feature's own value scaled from its lowest (0) to its highest (1) sample
by_feature = df.groupby(FEATURE)[FEATURE_VALUE]
df["position"] = (df[FEATURE_VALUE] - by_feature.transform("min")) / (
    by_feature.transform("max") - by_feature.transform("min")
)
# Most important feature (largest mean |SHAP|) on top; ggplot draws the first level at the bottom
importance = df[SHAP].abs().groupby(df[FEATURE]).mean().sort_values()
feature_order = importance.index.tolist()

plot = (
    ggplot(df, aes(x=SHAP, y=FEATURE, color="position"))
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.6)
    + geom_point(size=1.3, stroke=0, position=position_jitter(width=0, height=0.3, random_state=42))
    + scale_y_discrete(limits=feature_order)
    + scale_color_gradient2(
        low=LOW_COLOR,
        mid=MID_COLOR,
        high=HIGH_COLOR,
        midpoint=0.5,
        limits=(0, 1),
        breaks=[0, 1],
        labels=["Low", "High"],
    )
    + labs(title="shap-summary · python · plotnine · anyplot.ai", color="Feature value\n(low → high)")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.12),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.04),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
    )
)

ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
