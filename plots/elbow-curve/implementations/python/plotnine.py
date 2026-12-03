""" anyplot.ai
elbow-curve: Elbow Curve for K-Means Clustering
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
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
    geom_line,
    geom_point,
    geom_vline,
    ggplot,
    labs,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
K = "Number of Clusters (k)"  # role: k_values
INERTIA = "Inertia (Within-Cluster Sum of Squares)"  # role: inertia

# Data: replace this block with your own table, for example df = pd.read_csv("inertia.csv")
np.random.seed(42)
base_inertias = [1000, 500, 280, 150, 120, 100, 85, 75, 68, 62]
noise = np.random.uniform(-5, 5, len(base_inertias))
df = pd.DataFrame(
    {
        K: list(range(1, len(base_inertias) + 1)),
        INERTIA: [max(10, base + n) for base, n in zip(base_inertias, noise, strict=True)],
    }
)

# Plot: reads only df and the constants above
# Elbow = the point farthest from the straight line joining the first and last point
k_norm = (df[K] - df[K].min()) / (df[K].max() - df[K].min())
inertia_norm = (df[INERTIA] - df[INERTIA].min()) / (df[INERTIA].max() - df[INERTIA].min())
elbow_row = (inertia_norm - (1 - k_norm)).abs().idxmax()
optimal_k = df.loc[elbow_row, K]

plot = (
    ggplot(df, aes(x=K, y=INERTIA))
    + geom_line(color=IMPRINT_PALETTE[0], size=1.0, alpha=0.9)
    + geom_point(color=IMPRINT_PALETTE[0], size=2.5)
    + geom_vline(xintercept=optimal_k, linetype="dashed", color=IMPRINT_PALETTE[1], size=0.75, alpha=0.8)
    + annotate(
        "text",
        x=optimal_k + 0.25,
        y=df.loc[elbow_row, INERTIA] + 0.08 * df[INERTIA].max(),
        label=f"Optimal k = {optimal_k}",
        size=8,
        color=IMPRINT_PALETTE[1],
        ha="left",
        fontweight="bold",
    )
    + labs(title="elbow-curve · python · plotnine · anyplot.ai")
    + scale_x_continuous(breaks=df[K].tolist())
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        plot_title=element_text(size=12, color=INK, weight="bold"),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
