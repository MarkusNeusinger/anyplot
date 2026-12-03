"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: letsplot 4.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    geom_vline,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    theme,
    theme_minimal,
)
from sklearn.datasets import load_iris
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SEPAL_LENGTH = "Sepal length"  # role: features
SEPAL_WIDTH = "Sepal width"  # role: extra
PETAL_LENGTH = "Petal length"  # role: extra
PETAL_WIDTH = "Petal width"  # role: extra
LABELS = "Species"  # role: labels

FEATURES = [SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH]

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[LABELS] = [iris.target_names[i] for i in iris.target]

# Plot: reads only df and the constants above
pca = PCA(n_components=2)
measurements = df[FEATURES].fillna(df[FEATURES].mean())  # a missing measurement takes its column mean
scaled = StandardScaler().fit_transform(measurements)
coords = pca.fit_transform(scaled)
var_explained = pca.explained_variance_ratio_ * 100
pc1, pc2 = f"PC1 ({var_explained[0]:.1f}%)", f"PC2 ({var_explained[1]:.1f}%)"

scores_df = pd.DataFrame({pc1: coords[:, 0], pc2: coords[:, 1], LABELS: df[LABELS]})

# One common factor puts the unit-length loading circle at 80 % of the largest score
loading_scale = 0.8 * np.abs(coords).max()
loadings = pca.components_.T * loading_scale
loadings_df = pd.DataFrame(
    {"x_start": 0.0, "y_start": 0.0, "x_end": loadings[:, 0], "y_end": loadings[:, 1], "variable": FEATURES}
)

limit = max(np.abs(coords).max(), loading_scale * 1.25) * 1.5

# Labels sit just outside the circle along each arrow, aligned away from the origin, and are
# pushed apart vertically where arrows point the same way
outward = 1.1 * loading_scale / np.hypot(loadings_df["x_end"], loadings_df["y_end"])
loadings_df["label_x"] = loadings_df["x_end"] * outward
loadings_df["label_y"] = loadings_df["y_end"] * outward
order = np.argsort(loadings_df["label_y"].to_numpy())
gap = 0.13 * loading_scale
for rank, idx in enumerate(order[1:], start=1):
    below = order[rank - 1]
    shortfall = gap - (loadings_df.loc[idx, "label_y"] - loadings_df.loc[below, "label_y"])
    if shortfall > 0:
        loadings_df.loc[idx, "label_y"] += shortfall
# Labels of near-horizontal arrows clear the cloud of points: they sit right-aligned at the panel edge
edge = (loadings_df["label_x"] > 0) & (loadings_df["label_y"].abs() < 0.3 * loading_scale)
loadings_df.loc[edge, "label_x"] = 0.97 * limit
right_side = (loadings_df["label_x"] >= 0) & ~edge
label_layers = [
    geom_text(data=side, mapping=aes(x="label_x", y="label_y", label="variable"), size=6, color=INK, hjust=hjust)
    for side, hjust in ((loadings_df[right_side], 0), (loadings_df[~right_side], 1))
    if len(side)
]

theta = np.linspace(0, 2 * np.pi, 200)
circle_df = pd.DataFrame({"x": loading_scale * np.cos(theta), "y": loading_scale * np.sin(theta)})


plot = (
    ggplot()
    + geom_hline(yintercept=0, color=INK_MUTED, size=0.4, linetype="dashed")
    + geom_vline(xintercept=0, color=INK_MUTED, size=0.4, linetype="dashed")
    + geom_path(data=circle_df, mapping=aes(x="x", y="y"), color=INK_MUTED, size=0.6)
    + geom_point(data=scores_df, mapping=aes(x=pc1, y=pc2, color=LABELS), size=3, alpha=0.8)
    + geom_segment(
        data=loadings_df,
        mapping=aes(x="x_start", y="y_start", xend="x_end", yend="y_end"),
        color=INK,
        size=1.0,
        arrow=arrow(length=10, type="open"),
    )
    + sum(label_layers[1:], label_layers[0])
    + labs(x=pc1, y=pc2, title="biplot-pca · python · letsplot · anyplot.ai", color=LABELS)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + coord_fixed(ratio=1, xlim=[-limit, limit], ylim=[-limit, limit])
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=13, color=INK),
        axis_text=element_text(size=11, color=INK_SOFT),
        axis_line=element_blank(),
        plot_title=element_text(size=15, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=11, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
)

# The fixed aspect leaves the canvas edges unpainted: a one-panel grid carries the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
