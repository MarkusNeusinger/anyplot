"""anyplot.ai
biplot-pca: PCA Biplot with Scores and Loading Vectors
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
    scale_x_continuous,
    scale_y_continuous,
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURES = ["Sepal length", "Sepal width", "Petal length", "Petal width"]  # role: feature_
SPECIES = "Species"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=FEATURES)
df[SPECIES] = [iris.target_names[i] for i in iris.target]

# Plot: reads only df and the constants above
complete = df.dropna(subset=FEATURES)  # PCA needs complete rows; incomplete ones are left out
standardized = StandardScaler().fit_transform(complete[FEATURES])
pca = PCA(n_components=2)
scores = pca.fit_transform(standardized)
variance = pca.explained_variance_ratio_ * 100
scores_df = pd.DataFrame({"PC1": scores[:, 0], "PC2": scores[:, 1], SPECIES: complete[SPECIES].to_numpy()})

# Arrows are correlations of each variable with PC1 and PC2 (unit circle = correlation 1);
# one common factor puts arrows and circle alike on the score scale
correlations = np.array(
    [[np.corrcoef(standardized[:, j], scores[:, k])[0, 1] for k in range(2)] for j in range(len(FEATURES))]
)
loading_scale = 1.1 * np.abs(scores).max()
tips = correlations * loading_scale
direction = tips / np.linalg.norm(tips, axis=1, keepdims=True)
pad = 0.05 * loading_scale
# Near-parallel arrows: the higher tip's label goes above its tip, the lower one's below
angle = np.arctan2(tips[:, 1], tips[:, 0])
neighbours = np.abs(angle[:, None] - angle[None, :]) < 0.25
neighbour_mean_y = neighbours @ tips[:, 1] / neighbours.sum(axis=1)
stagger = np.sign(tips[:, 1] - neighbour_mean_y) * pad * 0.9
arrows_df = pd.DataFrame(
    {
        "x_start": 0.0,
        "y_start": 0.0,
        "x_end": tips[:, 0],
        "y_end": tips[:, 1],
        "label_x": tips[:, 0] + direction[:, 0] * pad,
        "label_y": tips[:, 1] + direction[:, 1] * pad + stagger,
        "hjust": np.where(direction[:, 0] >= 0, 0.0, 1.0),
        "variable": FEATURES,
    }
)
theta = np.linspace(0, 2 * np.pi, 200)
circle_df = pd.DataFrame({"x": loading_scale * np.cos(theta), "y": loading_scale * np.sin(theta)})
# Circle caption just outside the circle at its lower right
cap_angle = np.deg2rad(-60)
caption_df = pd.DataFrame(
    {
        "x": [(loading_scale + 1.6 * pad) * np.cos(cap_angle)],
        "y": [(loading_scale + 1.6 * pad) * np.sin(cap_angle)],
        "text": ["unit circle: correlation 1"],
    }
)

# Limits from the data: scores, labels, caption and the reference circle, with a margin
extent = max(np.abs(scores).max(), loading_scale, np.abs(arrows_df[["label_x", "label_y"]]).to_numpy().max()) * 1.06
extent = max(extent, caption_df["x"].iloc[0] + 0.9 * loading_scale)

plot = (
    ggplot()
    + geom_hline(yintercept=0, color=GRID, size=0.5, linetype="dashed")
    + geom_vline(xintercept=0, color=GRID, size=0.5, linetype="dashed")
    + geom_path(aes(x="x", y="y"), data=circle_df, color=INK_SOFT, size=0.4, linetype="dotted")
    + geom_point(aes(x="PC1", y="PC2", color=SPECIES), data=scores_df, size=3, alpha=0.75)
    + geom_segment(
        aes(x="x_start", y="y_start", xend="x_end", yend="y_end"),
        data=arrows_df,
        color=INK,
        size=0.9,
        arrow=arrow(length=10, angle=22, type="open"),
    )
    + geom_text(aes(x="label_x", y="label_y", label="variable", hjust="hjust"), data=arrows_df, size=5, color=INK)
    + geom_text(aes(x="x", y="y", label="text"), data=caption_df, size=4.5, color=INK_SOFT, hjust=0.0)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(limits=[-extent, extent])
    + scale_y_continuous(limits=[-extent, extent])
    + coord_fixed()
    + labs(
        x=f"PC1 ({variance[0]:.1f}% of variance)",
        y=f"PC2 ({variance[1]:.1f}% of variance)",
        title="biplot-pca · python · letsplot · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=13, color=INK),
        axis_text=element_text(size=11, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
    )
)

# The fixed aspect leaves the canvas edges transparent: the one-panel grid paints them
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
