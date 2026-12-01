"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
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
from scipy.cluster.hierarchy import linkage
from sklearn.datasets import load_iris


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CUT_SHARE = 0.7  # branches below this share of the top merge distance take their species color
MIXED = "Cross-cluster"  # merges that join different species

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv", index_col=0)
iris = load_iris()
np.random.seed(42)
indices = np.sort(np.concatenate([np.random.choice(np.where(iris.target == k)[0], 5, replace=False) for k in range(3)]))
species_names = [iris.target_names[iris.target[i]].capitalize() for i in indices]
df = pd.DataFrame(
    iris.data[indices],
    index=[f"{name}-{j + 1}" for j, name in enumerate(species_names)],
    columns=[c.replace(" (cm)", "") for c in iris.feature_names],
)

# Plot: reads only df and the constants above
labels = list(df.index)
features = df.to_numpy()
species = [label.rpartition("-")[0] or label for label in labels]
groups = list(dict.fromkeys(species))
linkage_matrix = linkage(features, method="ward")

# Build dendrogram segment coordinates from the linkage matrix
n = len(labels)
leaf_positions = {i: float(i) for i in range(n)}
node_heights = dict.fromkeys(range(n), 0.0)
node_cluster = dict(enumerate(species))
segments = []
max_dist = linkage_matrix[:, 2].max()
color_threshold = CUT_SHARE * max_dist

for i, (left, right, dist, _) in enumerate(linkage_matrix):
    left, right = int(left), int(right)
    new_node = n + i
    left_pos = leaf_positions[left]
    right_pos = leaf_positions[right]
    leaf_positions[new_node] = (left_pos + right_pos) / 2
    node_heights[new_node] = dist

    left_cl, right_cl = node_cluster[left], node_cluster[right]
    node_cluster[new_node] = left_cl if left_cl == right_cl else MIXED
    cluster_label = node_cluster[new_node] if dist < color_threshold else MIXED

    lh, rh = node_heights[left], node_heights[right]
    for seg in [(left_pos, lh, left_pos, dist), (right_pos, rh, right_pos, dist), (left_pos, dist, right_pos, dist)]:
        segments.append(
            {
                "x": seg[0],
                "y": seg[1],
                "xend": seg[2],
                "yend": seg[3],
                "cluster": cluster_label,
                "merge_dist": round(dist, 2),
            }
        )

segment_df = pd.DataFrame(segments)
label_df = pd.DataFrame(
    {
        "x": [leaf_positions[i] for i in range(n)],
        "y": 0.0,
        "label": [f"{s[:3]}{label[len(s) :]}" for s, label in zip(species, labels, strict=True)],
        "cluster": species,
    }
)

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend", color="cluster"),
        data=segment_df,
        size=1.5,
        tooltips=layer_tooltips().title("@cluster").line("Merge distance|@merge_dist").min_width(180),
    )
    + geom_point(
        aes(x="x", y="y", color="cluster"),
        data=label_df,
        size=2.5,
        shape=16,
        show_legend=False,
        tooltips=layer_tooltips().title("@cluster").line("Sample|@label"),
    )
    + geom_text(
        aes(x="x", y="y", label="label", color="cluster"),
        data=label_df.assign(y=-max_dist * 0.05),
        angle=45,
        hjust=1,
        vjust=1,
        size=5,
        family="monospace",
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, breaks=[*groups, MIXED], name="Cluster")
    + scale_x_continuous(expand=[0.06, 0.02])
    + scale_y_continuous(name="Ward Linkage Distance", limits=[-max_dist * 0.22, max_dist * 1.07], expand=[0, 0])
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
