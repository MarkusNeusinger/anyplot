""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import to_rgb
from plotnine import (
    aes,
    element_rect,
    element_text,
    geom_label,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    labs,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per predicted class in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DARK_TEXT = "#1A1A17"  # ink for labels on strongly tinted boxes
LIGHT_TEXT = "#F0EFE8"  # ink for labels on dark boxes
LEAF_WIDTH = 0.9  # box width of a leaf, in leaf slots
INNER_WIDTH = 1.6  # box width of an inner node, which carries the longer rule
BOX_HEIGHT = 0.66  # box height, in tree levels
YES_ANSWER = "yes"  # branch answer drawn on the left

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
PARENT_ID = "Parent"  # role: parent_id
BRANCH = "Branch"  # role: branch
SPLIT_RULE = "Split rule"  # role: split_rule
N_SAMPLES = "Samples"  # role: n_samples
PREDICTION = "Predicted species"  # role: prediction
CLASS_SHARE = "Class share"  # role: class_share

# Data: replace this block with your own node table, for example df = pd.read_csv("tree_nodes.csv")
iris = load_iris()
model = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=0).fit(iris.data, iris.target)
tree = model.tree_
rows = []
for node in range(tree.node_count):
    counts = tree.value[node][0]
    parent = next((p for p in range(node) if node in (tree.children_left[p], tree.children_right[p])), None)
    is_leaf = tree.children_left[node] == -1
    rows.append(
        {
            NODE_ID: f"n{node + 1}",
            PARENT_ID: "" if parent is None else f"n{parent + 1}",
            BRANCH: "" if parent is None else ("yes" if tree.children_left[parent] == node else "no"),
            SPLIT_RULE: "" if is_leaf else f"{iris.feature_names[tree.feature[node]]} <= {tree.threshold[node]:.2f}",
            N_SAMPLES: int(tree.n_node_samples[node]),
            PREDICTION: str(iris.target_names[np.argmax(counts)]),
            CLASS_SHARE: round(float(counts.max() / counts.sum()), 2),
        }
    )
df = pd.DataFrame(rows)

# Plot: tree layout computed from parent links (yes child left), reads only df and the constants
nodes = df.copy()
nodes[PARENT_ID] = nodes[PARENT_ID].fillna("").astype(str)
nodes[BRANCH] = nodes[BRANCH].fillna("").astype(str)
nodes[SPLIT_RULE] = nodes[SPLIT_RULE].fillna("").astype(str)
nodes[NODE_ID] = nodes[NODE_ID].astype(str)
has_parent = nodes[PARENT_ID].isin(nodes[NODE_ID])
children = {
    pid: grp.sort_values(BRANCH, key=lambda b: b.str.lower().ne(YES_ANSWER), kind="stable")[NODE_ID].tolist()
    for pid, grp in nodes[has_parent].groupby(PARENT_ID, sort=False)
}
roots = nodes.loc[~has_parent, NODE_ID].tolist()

# Leaves take consecutive slots in yes-first order; inner nodes sit centered over their children
pos_x, depth, order = {}, dict.fromkeys(roots, 0), []
stack = roots[::-1]
while stack:
    node = stack.pop()
    order.append(node)
    for child in reversed(children.get(node, [])):
        if child in depth:
            continue
        depth[child] = depth[node] + 1
        stack.append(child)
leaf_slot = 0
for node in order:
    if node not in children:
        pos_x[node] = leaf_slot
        leaf_slot += 1
for node in reversed(order):
    if node in children:
        pos_x[node] = np.mean([pos_x[c] for c in children[node]])

nodes["x"] = nodes[NODE_ID].map(pos_x)
nodes["y"] = -nodes[NODE_ID].map(depth).astype(float)
nodes["is_leaf"] = ~nodes[NODE_ID].isin(children)
half_width = np.where(nodes["is_leaf"], LEAF_WIDTH, INNER_WIDTH) / 2
nodes["xmin"] = nodes["x"] - half_width
nodes["xmax"] = nodes["x"] + half_width
nodes["ymin"] = nodes["y"] - BOX_HEIGHT / 2
nodes["ymax"] = nodes["y"] + BOX_HEIGHT / 2

nodes[PREDICTION] = nodes[PREDICTION].astype(str)
classes = nodes[PREDICTION].unique().tolist()
class_values = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(classes))]
class_color = dict(zip(classes, class_values, strict=True))
share_floor = 1 / len(classes)
alpha_range = (0.18, 0.85)

# Purer nodes get a stronger tone; text ink follows the blended box tone, so labels stay readable
share = nodes[CLASS_SHARE].astype(float)
nodes["strength"] = np.interp(share.fillna(share_floor).clip(share_floor, 1), (share_floor, 1), alpha_range)
page_rgb = np.array(to_rgb(PAGE_BG))
blended = [
    np.array(to_rgb(class_color[c])) * a + page_rgb * (1 - a)
    for c, a in zip(nodes[PREDICTION], nodes["strength"], strict=True)
]
luminance = [0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in blended]
nodes["ink"] = np.where(np.array(luminance) > 0.42, DARK_TEXT, LIGHT_TEXT)

nodes["headline"] = np.where(nodes["is_leaf"], nodes[PREDICTION], nodes[SPLIT_RULE])
nodes["details"] = (
    "n = "
    + nodes[N_SAMPLES].map(lambda n: "n/a" if pd.isna(n) else f"{n:.0f}")
    + np.where(nodes["is_leaf"], "", "  ·  " + nodes[PREDICTION])
    + "\nshare "
    + share.map(lambda s: "n/a" if pd.isna(s) else f"{s:.2f}")
)

edges = nodes[has_parent].merge(
    nodes[[NODE_ID, "x", "ymin"]].rename(columns={NODE_ID: PARENT_ID, "x": "px", "ymin": "py"}), on=PARENT_ID
)
edges["label_x"] = (edges["px"] + edges["x"]) / 2
edges["label_y"] = (edges["py"] + edges["ymax"]) / 2

max_depth = max(depth.values())
title = "tree-classification · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    + geom_segment(aes(x="px", y="py", xend="x", yend="ymax"), data=edges, color=INK_SOFT, size=0.8, lineend="round")
    + geom_label(
        aes(x="label_x", y="label_y", label=BRANCH),
        data=edges,
        size=8,
        color=INK_SOFT,
        fill=PAGE_BG,
        label_size=0,
        fontstyle="italic",
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=PREDICTION, alpha="strength"),
        data=nodes,
        color=INK_SOFT,
        size=0.4,
    )
    + geom_text(
        aes(x="x", y="y", label="headline", color="ink"),
        data=nodes,
        nudge_y=BOX_HEIGHT * 0.2,
        size=8.5,
        fontweight="bold",
    )
    + geom_text(
        aes(x="x", y="y", label="details", color="ink"),
        data=nodes,
        nudge_y=-BOX_HEIGHT * 0.14,
        size=7.5,
        lineheight=1.25,
    )
    + scale_fill_manual(
        values=class_values, limits=classes, name=PREDICTION, guide=guide_legend(override_aes={"alpha": alpha_range[1]})
    )
    + scale_alpha_identity()
    + scale_color_identity()
    + scale_x_continuous(limits=(nodes["xmin"].min() - 0.05, nodes["xmax"].max() + 0.05), expand=(0, 0))
    + scale_y_continuous(limits=(-max_depth - 0.45, 0.45), expand=(0, 0))
    + labs(title=title, caption="Stronger tone = purer node (higher class share)  ·  yes branch on the left")
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center", margin={"b": 8}),
        plot_caption=element_text(color=INK_SOFT, size=8, ha="center"),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=9),
        legend_text=element_text(color=INK_SOFT, size=8),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
