""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-19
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
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.datasets import load_iris


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
CROSS = "Mixed species"
X, Y, X_END, Y_END = "x", "y", "xend", "yend"  # tree geometry derived from df
CLUSTER = "Species"
LABEL = "Sample"  # role: labels
FEATURES = ["sepal length (cm)", "sepal width (cm)", "petal length (cm)", "petal width (cm)"]  # role: feature_

# Data — Iris flower measurements (15 samples, 3 species): one flat table, one row per item
iris = load_iris()
np.random.seed(42)
indices = np.sort(
    np.concatenate(
        [np.random.choice(np.where(iris.target == k)[0], 5, replace=False) for k in range(len(iris.target_names))]
    )
)
names = [f"{iris.target_names[iris.target[i]].capitalize()}-{j + 1}" for j, i in enumerate(indices)]
df = pd.DataFrame(iris.data[indices], columns=FEATURES)
df.insert(0, LABEL, names)

# Plot
# Ward clustering of df; scipy gives the non-crossing leaf order and every link's coordinates
features = df[FEATURES].dropna()  # an item with a missing measurement is left out
tree = dendrogram(linkage(features.to_numpy(), method="ward"), no_plot=True)
leaf_labels = df.loc[features.index, LABEL].to_numpy()[tree["leaves"]]
leaf_groups = np.array([str(name).rsplit("-", 1)[0] for name in leaf_labels])

rows = []
for xs, ys in zip(tree["icoord"], tree["dcoord"], strict=True):
    # scipy places leaf j at x = 10 * j + 5; a link takes the group of the leaves it spans
    first, last = round((min(xs) - 5) / 10), round((max(xs) - 5) / 10)
    spanned = leaf_groups[first : last + 1]
    cluster = spanned[0] if len(set(spanned)) == 1 else CROSS
    for k in range(3):
        rows.append({X: (xs[k] - 5) / 10, Y: ys[k], X_END: (xs[k + 1] - 5) / 10, Y_END: ys[k + 1], CLUSTER: cluster})
segments = pd.DataFrame(rows)
leaves = pd.DataFrame({X: range(len(leaf_labels)), Y: 0.0, CLUSTER: leaf_groups, LABEL: leaf_labels})

top = segments[Y_END].max()
label_rows = leaves.copy()
label_rows[Y] = -top * 0.04
categories = sorted(set(leaf_groups)) + ([CROSS] if CROSS in set(segments[CLUSTER]) else [])

plot = (
    ggplot()
    + geom_segment(
        aes(x=X, y=Y, xend=X_END, yend=Y_END, color=CLUSTER),
        data=segments,
        size=1.5,
        tooltips=layer_tooltips().title(f"@{{{CLUSTER}}}"),
    )
    + geom_point(
        aes(x=X, y=Y, color=CLUSTER),
        data=leaves,
        size=2.5,
        shape=16,
        show_legend=False,
        tooltips=layer_tooltips().title(f"@{{{CLUSTER}}}").line(f"Sample|@{{{LABEL}}}"),
    )
    + geom_text(
        aes(x=X, y=Y, label=LABEL, color=CLUSTER),
        data=label_rows,
        angle=45,
        hjust=1,
        vjust=1,
        size=4,
        family="monospace",
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=categories, name=CLUSTER)
    + scale_x_continuous(expand=[0.09, 0.02])
    + scale_y_continuous(
        name="Ward Linkage Distance",
        limits=[-top * 0.27, top * 1.07],
        expand=[0, 0],
        breaks=list(np.arange(0, top + 1, 2)),
    )
    + labs(x="", title="dendrogram-basic · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title_y=element_text(size=12, color=INK_SOFT, margin=[0, 8, 0, 0]),
        axis_text_y=element_text(size=10, color=INK_SOFT),
        axis_text_x=element_blank(),
        axis_ticks_x=element_blank(),
        axis_ticks_y=element_line(size=0.4, color=INK_SOFT),
        axis_line_y=element_line(size=0.6, color=INK_SOFT),
        panel_grid_major_y=element_line(size=0.3, color=INK_MUTED),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=10, color=INK),
        plot_margin=[25, 15, 20, 10],
    )
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
