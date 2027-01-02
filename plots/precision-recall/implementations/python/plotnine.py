""" anyplot.ai
precision-recall: Precision-Recall Curve
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_step,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from sklearn.metrics import average_precision_score, precision_recall_curve


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the model curve, position 2 for the baseline
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
Y_TRUE = "Owl call present"  # role: y_true
Y_SCORES = ["Detector score"]  # role: y_scores

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
# 500 night recordings from a forest, about a fifth of them with an owl call
rng = np.random.default_rng(42)
n_samples = 500
labels = rng.choice([0, 1], size=n_samples, p=[0.8, 0.2])
# Recordings with a call score higher on average
scores = np.where(labels == 1, rng.beta(5, 2, size=n_samples), rng.beta(2, 5, size=n_samples))
df = pd.DataFrame({Y_TRUE: labels, Y_SCORES[0]: scores})

# Plot: reads only df and the constants above
RECALL = "Recall (Sensitivity)"
PRECISION = "Precision (Positive Predictive Value)"
SERIES = "Series"

valid = df.dropna(subset=[Y_TRUE, Y_SCORES[0]])
is_positive = (valid[Y_TRUE] == valid[Y_TRUE].max()).astype(int)
precision, recall, _ = precision_recall_curve(is_positive, valid[Y_SCORES[0]])
ap_score = average_precision_score(is_positive, valid[Y_SCORES[0]])
series_name = f"Owl call detector (AP = {ap_score:.3f})"
# sklearn returns recall falling; reverse it so the curve runs from recall 0 to 1
curve = pd.DataFrame({RECALL: recall[::-1], PRECISION: precision[::-1], SERIES: series_name})

# Baseline: a random detector sits at the share of recordings with a call
baseline = float(is_positive.mean())

plot = (
    ggplot(curve, aes(x=RECALL, y=PRECISION, color=SERIES))
    + geom_step(size=1.2, direction="vh")
    + scale_color_manual(values=[IMPRINT_PALETTE[0]])
    + geom_hline(yintercept=baseline, linetype="dashed", color=IMPRINT_PALETTE[1], size=0.9)
    + annotate(
        "text",
        x=0.02,
        y=baseline - 0.06,
        label=f"Share of recordings with a call = {baseline:.2f}",
        ha="left",
        size=9,
        color=INK,
    )
    + labs(title="precision-recall · python · plotnine · anyplot.ai")
    + scale_x_continuous(limits=(0, 1), breaks=[0, 0.2, 0.4, 0.6, 0.8, 1.0])
    + scale_y_continuous(limits=(0, 1), breaks=[0, 0.2, 0.4, 0.6, 0.8, 1.0])
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        text=element_text(size=7),
        plot_title=element_text(size=12, color=INK, ha="center"),
        legend_position=(0.06, 0.40),
        legend_direction="vertical",
        legend_title=element_blank(),
        legend_background=element_rect(fill="none", color="none"),
        legend_key=element_rect(fill="none", color="none"),
        legend_text=element_text(size=10, color=INK),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
