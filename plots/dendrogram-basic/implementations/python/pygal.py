""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: pygal 3.1.3 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file (pygal.py) from shadowing the installed pygal package
_here = os.path.dirname(os.path.realpath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p) != _here]
os.chdir(_here)

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.cluster.hierarchy import fcluster, linkage


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series is always #009E73
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
N_CLUSTERS = 3  # branches below the cut that gives three groups take one color each

# Columns: set these to your table's column names
ITEM = "Sample"  # role: labels
DISTANCE = "Ward's Distance"  # role: linkage_matrix

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)
species_specs = {
    "Setosa": ([5.0, 3.4, 1.5, 0.3], [0.35, 0.35, 0.25, 0.12]),
    "Versicolor": ([5.9, 2.8, 4.3, 1.3], [0.5, 0.35, 0.5, 0.25]),
    "Virginica": ([6.6, 3.0, 5.5, 2.0], [0.55, 0.35, 0.55, 0.3]),
}
names = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]
rows = []
index = []
for species, (means, spreads) in species_specs.items():
    for i in range(5):
        index.append(f"{species}-{i + 1}")
        rows.append(np.array(means) + np.random.randn(4) * np.array(spreads))
df = pd.DataFrame(rows, index=pd.Index(index, name=ITEM), columns=names)

# Plot: reads only df and the constants above
labels = df.index.tolist()
n = len(labels)
linkage_matrix = linkage(df.to_numpy(dtype=float), method="ward")
cluster_ids = fcluster(linkage_matrix, t=N_CLUSTERS, criterion="maxclust")

# Leaf order from the tree (iterative traversal), so branches never cross
leaf_order = []
stack = [2 * n - 2]
while stack:
    node_id = stack.pop()
    if node_id < n:
        leaf_order.append(node_id)
    else:
        stack.append(int(linkage_matrix[node_id - n, 1]))
        stack.append(int(linkage_matrix[node_id - n, 0]))

node_x = {leaf_id: pos for pos, leaf_id in enumerate(leaf_order)}
node_height = dict.fromkeys(range(n), 0.0)
node_cluster = {leaf_id: int(cluster_ids[leaf_id]) for leaf_id in range(n)}

# One palette color per cluster, in order of appearance along the leaves
cluster_order = list(dict.fromkeys(node_cluster[leaf_id] for leaf_id in leaf_order))
cluster_colors = {cid: IMPRINT_PALETTE[i] for i, cid in enumerate(cluster_order)}
cluster_names = {cid: f"Cluster {i + 1}" for i, cid in enumerate(cluster_order)}
MIXED_COLOR = INK_MUTED  # theme-adaptive, for merges that join different clusters

u_shapes = []
max_dist = linkage_matrix[:, 2].max()
for idx in range(len(linkage_matrix)):
    left = int(linkage_matrix[idx, 0])
    right = int(linkage_matrix[idx, 1])
    dist = linkage_matrix[idx, 2]
    new_node = n + idx
    node_x[new_node] = (node_x[left] + node_x[right]) / 2
    node_height[new_node] = dist

    if node_cluster[left] == node_cluster[right]:
        node_cluster[new_node] = node_cluster[left]
        color = cluster_colors[node_cluster[left]]
    else:
        node_cluster[new_node] = -1
        color = MIXED_COLOR

    # Stroke width scales with merge distance; the minimum keeps the lower branches visible
    stroke_w = 5 + 8 * (dist / max_dist)
    points = [
        (node_x[left], node_height[left]),
        (node_x[left], dist),
        (node_x[right], dist),
        (node_x[right], node_height[right]),
    ]
    u_shapes.append((color, stroke_w, dist, points))

ordered_labels = [labels[i] for i in leaf_order]

# Title with length-scaled fontsize
title = "Iris Species Clustering · dendrogram-basic · python · pygal · anyplot.ai"
title_len = len(title)
title_fontsize = round(66 * 67 / title_len) if title_len > 67 else 66

u_shape_colors = tuple(color for color, _, _, _ in u_shapes)

# Style — Imprint palette, theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=u_shape_colors,
    title_font_size=title_fontsize,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
    opacity=1.0,
)

# Chart — pygal XY configured as dendrogram (3200×1800 landscape)
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=ITEM,
    y_title=DISTANCE,
    show_legend=True,
    show_dots=False,
    fill=False,
    show_x_guides=False,
    show_y_guides=True,
    show_minor_x_labels=False,
    x_label_rotation=35,
    truncate_label=30,
    xrange=(-1.0, n),
    range=(0, max_dist * 1.05),
    margin_top=50,
    margin_bottom=80,
    margin_left=100,
    margin_right=80,
    legend_at_bottom=True,
    legend_box_size=30,
    tooltip_border_radius=10,
    print_values=False,
    spacing=35,
    js=[],
)

# Custom x-axis labels at leaf positions
chart.x_labels = list(range(n))
chart.x_labels_major = list(range(n))
chart.x_value_formatter = lambda x: ordered_labels[int(round(x))] if 0 <= round(x) < n else ""

# Y-axis: whole-number distance ticks up to the largest merge
y_max_nice = int(np.ceil(max_dist))
step = max(1, round(y_max_nice / 5))
chart.y_labels = [{"value": v, "label": f"{v:.0f}"} for v in range(0, y_max_nice + 1, step)]

# Draw dendrogram: each U-shape is its own series; the first of each color carries the legend entry
color_names = {color: cluster_names[cid] for cid, color in cluster_colors.items()}
color_names[MIXED_COLOR] = "Between clusters"
named_colors = set()
for color, stroke_w, dist, points in u_shapes:
    series_name = None if color in named_colors else color_names[color]
    named_colors.add(color)
    chart.add(
        series_name,
        [{"value": p, "label": f"d={dist:.2f}"} for p in points],
        show_dots=False,
        stroke_style={"width": stroke_w, "linecap": "round", "linejoin": "round"},
        allow_interruptions=False,
    )

# Save: interactive HTML and PNG
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
