"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: plotnine 0.15.7 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import os
import sys


# Prevent this script's directory from shadowing the installed plotnine package.
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.datasets import load_iris


# Theme-adaptive chrome tokens (Imprint style guide)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SAMPLE = "Sample"  # role: labels
SPECIES = "Species"  # role: extra
SEPAL_LENGTH = "Sepal length (cm)"  # role: extra
SEPAL_WIDTH = "Sepal width (cm)"  # role: extra
PETAL_LENGTH = "Petal length (cm)"  # role: extra
PETAL_WIDTH = "Petal width (cm)"  # role: extra

# Constants
MIXED = "Mixed species"  # label of branches that join more than one group

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv")
iris = load_iris()
rng = np.random.default_rng(42)
indices = np.concatenate([rng.choice(np.where(iris.target == i)[0], 5, replace=False) for i in range(3)])
species = [iris.target_names[iris.target[i]].capitalize() for i in indices]
df = pd.DataFrame(
    {
        SAMPLE: [f"{sp}-{(k % 5) + 1}" for k, sp in enumerate(species)],
        SPECIES: species,
        SEPAL_LENGTH: iris.data[indices, 0],
        SEPAL_WIDTH: iris.data[indices, 1],
        PETAL_LENGTH: iris.data[indices, 2],
        PETAL_WIDTH: iris.data[indices, 3],
    }
)

# Plot: reads only df and the constants above
labels = df[SAMPLE].tolist()
groups = df[SPECIES].unique().tolist()
group_of = dict(zip(labels, df[SPECIES], strict=True))

# Hierarchical clustering with Ward's method on the numeric feature columns
linkage_matrix = linkage(df.drop(columns=[SAMPLE, SPECIES]).to_numpy(), method="ward")
dend = dendrogram(linkage_matrix, labels=labels, no_plot=True)

# Branch colors: a subtree that holds one group takes its color, otherwise it is "mixed"
color_map = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
color_map[MIXED] = INK_MUTED
n = len(labels)
node_groups = {i: {group_of[lbl]} for i, lbl in enumerate(labels)}
merge_types = []
for i, row in enumerate(linkage_matrix):
    node_groups[n + i] = node_groups[int(row[0])] | node_groups[int(row[1])]
    merge_types.append(next(iter(node_groups[n + i])) if len(node_groups[n + i]) == 1 else MIXED)

# Map each drawn link back to its merge through the merge height
height_to_merge = {}
for i, h in enumerate(linkage_matrix[:, 2]):
    height_to_merge.setdefault(round(h, 10), []).append(i)

segments = []
for xs, ys in zip(dend["icoord"], dend["dcoord"], strict=True):
    btype = merge_types[height_to_merge[round(max(ys), 10)].pop(0)]
    for k in range(3):
        segments.append({"x": xs[k], "xend": xs[k + 1], "y": ys[k], "yend": ys[k + 1], "branch_type": btype})

category_order = [*groups, MIXED]
segments_df = pd.DataFrame(segments)
segments_df["branch_type"] = pd.Categorical(segments_df["branch_type"], categories=category_order, ordered=True)

# Leaf labels below the baseline, colored by group; scipy places leaves at 5, 15, 25, ...
label_df = pd.DataFrame(
    {
        "x": [(i + 1) * 10 - 5 for i in range(n)],
        "label": dend["ivl"],
        "y": 0.0,
        "branch_type": pd.Categorical([group_of[lbl] for lbl in dend["ivl"]], categories=category_order, ordered=True),
    }
)

# Title: scale fontsize for title length (67-char baseline at 12pt)
title = "Iris Species Clustering · dendrogram-basic · python · plotnine · anyplot.ai"
title_fontsize = round(12 * 67 / len(title))

# Plot extents
y_max = linkage_matrix[:, 2].max() * 1.05
x_pad = (segments_df["xend"].max() - segments_df["x"].min()) * 0.04
x_min = (
    min(segments_df["x"].min(), segments_df["xend"].min()) - 3 * x_pad
)  # room for the 45° leaf label that ends at the first leaf
x_max = max(segments_df["x"].max(), segments_df["xend"].max()) + x_pad

plot = (
    ggplot()
    + geom_segment(aes(x="x", xend="xend", y="y", yend="yend", color="branch_type"), data=segments_df, size=1.2)
    + geom_text(
        aes(x="x", y="y", label="label", color="branch_type"),
        data=label_df,
        angle=45,
        ha="right",
        va="top",
        size=6.5,
        nudge_y=-y_max * 0.02,
        show_legend=False,
    )
    + scale_color_manual(values=color_map, name="Branch type")
    + scale_x_continuous(breaks=[], expand=(0, 0))
    + scale_y_continuous(breaks=np.arange(0, y_max, 2).tolist(), expand=(0, 0))
    + coord_cartesian(xlim=(x_min, x_max), ylim=(-y_max * 0.19, y_max))
    + labs(
        x="",
        y="Ward linkage distance",
        title=title,
        subtitle=f"Hierarchical clustering of {n} iris samples (Ward's method)",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=8, family="sans-serif"),
        axis_title_x=element_blank(),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 8}),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_blank(),
        axis_ticks_major_x=element_blank(),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK, margin={"b": 3}),
        plot_subtitle=element_text(size=8, color=INK_SOFT, margin={"b": 8}),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_minor_y=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_key=element_rect(fill="none", color="none"),
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
