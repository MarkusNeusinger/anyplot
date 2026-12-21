"""anyplot.ai
dendrogram-radial: Radial Dendrogram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from sklearn.datasets import make_blobs


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order, one per cluster
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_CLUSTERS = 4  # the tree is cut into this many clusters, colored as sectors
STRUCTURAL = "Between clusters"  # merges that join two different clusters
R_INNER = 0.46  # radius of the hub that holds the legend; the root sits on it

# Columns: set these to your table's column names
SAMPLE = "Sample"  # role: labels
FEATURES = ["CD3E", "CD19", "CD14", "NKG7", "IL7R", "MS4A1"]  # role: feature_

# Data: replace this block with your own table, for example
# df = pd.read_csv("expression.csv"); the standardised features, the linkage and
# the cluster assignment are derived from it below the block.
# Synthetic marker-gene expression profiles for 32 samples that form 4 latent cell types
expression, _ = make_blobs(n_samples=32, centers=4, n_features=len(FEATURES), cluster_std=1.6, random_state=42)
df = pd.DataFrame(expression, columns=FEATURES)
df.insert(0, SAMPLE, [f"S{i + 1:02d}" for i in range(len(df))])

# Plot
features = df[FEATURES].dropna()  # a leaf with a missing measurement is left out
sample_labels = list(df.loc[features.index, SAMPLE])
n_leaves = len(features)
z_scores = (features - features.mean()) / features.std(ddof=0).replace(0, 1)
linkage_matrix = linkage(z_scores.to_numpy(), method="average")
cluster_ids = fcluster(linkage_matrix, t=N_CLUSTERS, criterion="maxclust")

CELL_TYPES = [
    "T cells",
    "B cells",
    "Monocytes",
    "NK cells",
    "Dendritic cells",
    "Platelets",
    "Neutrophils",
    "Stem cells",
]
cell_type_names = {cid: CELL_TYPES[cid - 1] for cid in range(1, N_CLUSTERS + 1)}
color_values = {name: IMPRINT_PALETTE[cid - 1] for cid, name in cell_type_names.items()}
color_values[STRUCTURAL] = INK_MUTED  # merges joining two clusters

# Propagate cluster identity bottom-up through the linkage tree; a merge keeps
# its children's cluster label only while both sides still share one cluster,
# matching scipy's link_color_func node-id contract (node id = n_leaves + row)
node_cluster = {i: cluster_ids[i] for i in range(n_leaves)}
for i, (left, right, *_rest) in enumerate(linkage_matrix):
    left_cluster = node_cluster[int(left)]
    right_cluster = node_cluster[int(right)]
    node_cluster[n_leaves + i] = left_cluster if left_cluster == right_cluster else None

link_labels = {
    n_leaves + i: cell_type_names[node_cluster[n_leaves + i]] if node_cluster[n_leaves + i] is not None else STRUCTURAL
    for i in range(len(linkage_matrix))
}

ddata = dendrogram(
    linkage_matrix, no_plot=True, labels=sample_labels, link_color_func=lambda node_id: link_labels[node_id]
)

leaf_order = ddata["leaves"]  # sample positions, in drawing order
icoord = ddata["icoord"]
dcoord = ddata["dcoord"]
branch_labels = ddata["color_list"]

# Column names of the derived drawing tables
X, Y, PATH, CLUSTER = "x", "y", "path_id", "cluster"
X_IN, Y_IN, X_OUT, Y_OUT = "x_in", "y_in", "x_out", "y_out"
X_LABEL, Y_LABEL, ROTATION, HJUST = "x_label", "y_label", "rotation", "hjust"
TEXT, RING = "text", "ring_id"

# Radial layout: root at the center, leaves on the circumference, radius
# linear in merge height (angle clockwise from the top)
R_OUTER = 1.0
max_x = n_leaves * 10
max_height = linkage_matrix[:, 2].max()

# Branches: each scipy "U" shape (left riser, merge bar, right riser) becomes a
# radial line, an arc sampled at the merge radius and a radial line back down
branch_rows = []
for path_id, ((xl, _x1, xr, _x3), (yl, ym, _y2, yr), branch_label) in enumerate(
    zip(icoord, dcoord, branch_labels, strict=True)
):
    left_angle = xl / max_x * 2 * np.pi
    right_angle = xr / max_x * 2 * np.pi
    arc_points = max(2, round(abs(right_angle - left_angle) / (2 * np.pi) * n_leaves * 8))
    arc_angles = np.linspace(left_angle, right_angle, arc_points)
    angles = np.concatenate([[left_angle, left_angle], arc_angles, [right_angle]])
    heights = np.concatenate([[yl, ym], np.full(arc_points, ym), [yr]])
    radii = R_OUTER - heights / max_height * (R_OUTER - R_INNER)
    branch_rows.append(
        pd.DataFrame({PATH: path_id, X: radii * np.sin(angles), Y: radii * np.cos(angles), CLUSTER: branch_label})
    )

branches_df = pd.concat(branch_rows, ignore_index=True)

# Leaves: an outer tick (redundant cluster encoding) plus a label that reads
# outward and stays upright on both halves of the circle
leaf_angles = (5 + np.arange(n_leaves) * 10) / max_x * 2 * np.pi
angle_deg = np.degrees(leaf_angles)
right_half = angle_deg < 180
leaves_df = pd.DataFrame(
    {
        SAMPLE: [sample_labels[i] for i in leaf_order],
        CLUSTER: [cell_type_names[cluster_ids[i]] for i in leaf_order],
        X_IN: R_OUTER * np.sin(leaf_angles),
        Y_IN: R_OUTER * np.cos(leaf_angles),
        X_OUT: (R_OUTER + 0.035) * np.sin(leaf_angles),
        Y_OUT: (R_OUTER + 0.035) * np.cos(leaf_angles),
        X_LABEL: (R_OUTER + 0.075) * np.sin(leaf_angles),
        Y_LABEL: (R_OUTER + 0.075) * np.cos(leaf_angles),
        ROTATION: np.where(right_half, 90 - angle_deg, 270 - angle_deg),
        HJUST: np.where(right_half, 0, 1),
    }
)

# Faint dashed rings at thirds of the maximum merge distance give the radius a scale
ring_angles = np.linspace(0, 2 * np.pi, 120)
ring_rows = []
ring_labels = []
for ring_id, fraction in enumerate([1 / 3, 2 / 3]):
    ring_height = fraction * max_height
    ring_radius = R_OUTER - fraction * (R_OUTER - R_INNER)
    ring_rows.append(
        pd.DataFrame({RING: ring_id, X: ring_radius * np.sin(ring_angles), Y: ring_radius * np.cos(ring_angles)})
    )
    ring_labels.append(
        {X: ring_radius * np.sin(0.0), Y: ring_radius * np.cos(0.0), TEXT: f"distance {ring_height:.1f}"}
    )

rings_df = pd.concat(ring_rows, ignore_index=True)
ring_labels_df = pd.DataFrame(ring_labels)

# Render
VIEW = R_OUTER * 1.3  # half-width of the square view around the tree
title = "dendrogram-radial · python · letsplot · anyplot.ai"
plot = (
    ggplot()
    + geom_path(
        aes(x=X, y=Y, group=RING),
        data=rings_df,
        color=INK_MUTED,
        size=0.4,
        alpha=0.5,
        linetype="dashed",
        show_legend=False,
    )
    + geom_text(
        aes(x=X, y=Y, label=TEXT),
        data=ring_labels_df,
        color=INK_MUTED,
        size=5,
        hjust=0.5,
        vjust=-0.3,
        show_legend=False,
    )
    + geom_path(aes(x=X, y=Y, group=PATH, color=CLUSTER), data=branches_df, size=1.1)
    + geom_segment(
        aes(x=X_IN, y=Y_IN, xend=X_OUT, yend=Y_OUT, color=CLUSTER),
        data=leaves_df,
        size=3,
        show_legend=False,
        tooltips=layer_tooltips().line(f"Sample|@{SAMPLE}").line(f"Cluster|@{CLUSTER}"),
    )
    + geom_text(
        aes(x=X_LABEL, y=Y_LABEL, label=SAMPLE, angle=ROTATION, hjust=HJUST),
        data=leaves_df,
        color=INK_SOFT,
        size=8.5,
        vjust=0.5,
        show_legend=False,
    )
    + scale_color_manual(values=color_values, breaks=[*cell_type_names.values(), STRUCTURAL], name="")
    + coord_fixed(ratio=1, xlim=[-VIEW, VIEW], ylim=[-VIEW, VIEW])
    + labs(title=title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=16),
        legend_position=[0.5, 0.5],
        legend_justification=[0.5, 0.5],
        legend_background=element_blank(),
        legend_text=element_text(color=INK_SOFT, size=12),
        legend_key=element_blank(),
    )
)
# A fixed aspect leaves the canvas edges transparent: the one-panel grid paints them
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
