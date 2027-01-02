""" anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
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
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first series is always #009E73
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
N_CLUSTERS = 3  # branches below the cut that gives three groups take one color each
DISTANCE = "Ward's Distance"  # height-axis title

# Columns: set these to your table's column names
ITEM = "Sample"  # role: labels
FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: feature_

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Rows 6-10, 56-60 and 106-110 of the published Iris dataset (Fisher, 1936), in cm
df = pd.DataFrame(
    [
        ["Setosa-1", 5.4, 3.9, 1.7, 0.4],
        ["Setosa-2", 4.6, 3.4, 1.4, 0.3],
        ["Setosa-3", 5.0, 3.4, 1.5, 0.2],
        ["Setosa-4", 4.4, 2.9, 1.4, 0.2],
        ["Setosa-5", 4.9, 3.1, 1.5, 0.1],
        ["Versicolor-1", 5.7, 2.8, 4.5, 1.3],
        ["Versicolor-2", 6.3, 3.3, 4.7, 1.6],
        ["Versicolor-3", 4.9, 2.4, 3.3, 1.0],
        ["Versicolor-4", 6.6, 2.9, 4.6, 1.3],
        ["Versicolor-5", 5.2, 2.7, 3.9, 1.4],
        ["Virginica-1", 7.6, 3.0, 6.6, 2.1],
        ["Virginica-2", 4.9, 2.5, 4.5, 1.7],
        ["Virginica-3", 7.3, 2.9, 6.3, 1.8],
        ["Virginica-4", 6.7, 2.5, 5.8, 1.8],
        ["Virginica-5", 7.2, 3.6, 6.1, 2.5],
    ],
    columns=[ITEM, *FEATURES],
)

# Plot: reads only df and the constants above
# Items with a missing measurement are left out before the linkage; all features share one unit (cm), so no standardizing
df = df.dropna().reset_index(drop=True)
labels = df[ITEM].tolist()
n = len(labels)
linkage_matrix = linkage(df.drop(columns=ITEM).to_numpy(dtype=float), method="ward")
cluster_ids = fcluster(linkage_matrix, t=N_CLUSTERS, criterion="maxclust")

# Leaf order and U-shaped links from scipy's own layout; leaf i sits at x = 10 * i + 5, shifted here to i + 0.5 so the y-axis clears the first leaf
tree = dendrogram(linkage_matrix, no_plot=True)
leaf_order = tree["leaves"]
ordered_labels = [labels[i] for i in leaf_order]
leaf_cluster = {pos: int(cluster_ids[leaf_id]) for pos, leaf_id in enumerate(leaf_order)}

# One palette color per cluster, in order of appearance along the leaves
cluster_order = list(dict.fromkeys(leaf_cluster.values()))
cluster_colors = {cid: IMPRINT_PALETTE[i] for i, cid in enumerate(cluster_order)}
cluster_names = {cid: f"Cluster {i + 1}" for i, cid in enumerate(cluster_order)}
MIXED_COLOR = INK_MUTED  # theme-adaptive, for merges that join different clusters

# Merges at or above the cut that leaves N_CLUSTERS groups join different clusters
cut_distance = linkage_matrix[-max(1, min(N_CLUSTERS, n) - 1), 2]
max_dist = linkage_matrix[:, 2].max()

u_shapes = []
for xs, ys in zip(tree["icoord"], tree["dcoord"], strict=True):
    points = [((x - 5) / 10 + 0.5, y) for x, y in zip(xs, ys, strict=True)]
    dist = max(ys)
    if dist >= cut_distance:
        color = MIXED_COLOR
    else:
        color = cluster_colors[leaf_cluster[round(points[0][0] - 0.5)]]
    u_shapes.append((color, 5, dist, points))

# Legend entries follow the clusters along the tree, the between-cluster links last
legend_order = [*cluster_colors.values(), MIXED_COLOR]
u_shapes.sort(key=lambda u: legend_order.index(u[0]))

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
    opacity="1",
    stroke_opacity="1",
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
    xrange=(0, n),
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
)

# Custom x-axis labels at leaf positions
chart.x_labels = [i + 0.5 for i in range(n)]
chart.x_labels_major = [i + 0.5 for i in range(n)]
chart.x_value_formatter = lambda x: ordered_labels[int(round(x - 0.5))] if 0 <= round(x - 0.5) < n else ""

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
        [{"value": p, "label": f"merge at {dist:.2f}", "node": {"r": 9, "opacity": 0}} for p in points],
        formatter=lambda p: f"{DISTANCE} {p[1]:.2f}",
        show_dots=True,
        stroke_style={"width": stroke_w, "linecap": "round", "linejoin": "round"},
        allow_interruptions=False,
    )

# Save: interactive HTML and PNG
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
