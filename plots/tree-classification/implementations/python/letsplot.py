""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    scale_alpha,
    scale_color_manual,
    scale_fill_manual,
    theme,
)
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per predicted class, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
YES_ANSWER = "yes"  # the branch answer drawn on the left, as the tree layout convention puts it
SHARE_KEY = [0.5, 0.75, 1.0]  # class shares named in the purity key (a share lies between 0 and 1)

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
PARENT_ID = "Parent"  # role: parent_id
BRANCH = "Branch"  # role: branch
SPLIT_RULE = "Split rule"  # role: split_rule
N_SAMPLES = "Samples"  # role: n_samples
PREDICTION = "Predicted species"  # role: prediction
CLASS_SHARE = "Class share"  # role: class_share

# Data: replace this block with your own table, for example df = pd.read_csv("tree_nodes.csv")
iris = load_iris()
model = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=42).fit(iris.data, iris.target)
fitted = model.tree_
feature_names = [name.replace(" (cm)", "") for name in iris.feature_names]
parents = {}
for node in range(fitted.node_count):
    parents.update({fitted.children_left[node]: node, fitted.children_right[node]: node})
rows = []
for node in range(fitted.node_count):
    counts = fitted.value[node][0]
    is_leaf = fitted.children_left[node] == -1
    parent = parents.get(node)
    rows.append(
        {
            NODE_ID: f"n{node + 1}",
            PARENT_ID: "" if parent is None else f"n{parent + 1}",
            BRANCH: "" if parent is None else ("yes" if fitted.children_left[parent] == node else "no"),
            SPLIT_RULE: "" if is_leaf else f"{feature_names[fitted.feature[node]]} ≤ {fitted.threshold[node]:.2f} cm",
            N_SAMPLES: int(fitted.n_node_samples[node]),
            PREDICTION: iris.target_names[int(np.argmax(counts))],
            CLASS_SHARE: round(float(counts.max() / counts.sum()), 2),
        }
    )
df = pd.DataFrame(rows)

# Plot: tree layout derived from the parent links in df (yes child left, leaves on consecutive slots)
nodes = df.copy()
nodes[NODE_ID] = nodes[NODE_ID].astype(str)
known = set(nodes[NODE_ID])
nodes["parent_key"] = (
    nodes[PARENT_ID].fillna("").astype(str).where(nodes[PARENT_ID].fillna("").astype(str).isin(known), "")
)
nodes["yes_first"] = (nodes[BRANCH].fillna("").astype(str).str.lower() != YES_ANSWER).astype(int)
children = {
    parent: group.sort_values("yes_first", kind="stable")[NODE_ID].tolist()
    for parent, group in nodes[nodes["parent_key"] != ""].groupby("parent_key", sort=False)
}

depth, slot, order = {}, {}, []
stack = [(node_id, 0) for node_id in reversed(nodes.loc[nodes["parent_key"] == "", NODE_ID].tolist())]
while stack:
    node_id, level = stack.pop()
    if node_id in depth:
        continue
    depth[node_id] = level
    order.append(node_id)
    kids = children.get(node_id, [])
    if not kids:
        slot[node_id] = float(sum(1 for n in order if not children.get(n)) - 1)
    stack.extend((kid, level + 1) for kid in reversed(kids))
for node_id in sorted(depth, key=depth.get, reverse=True):
    if node_id not in slot:
        slot[node_id] = float(np.mean([slot[kid] for kid in children[node_id] if kid in slot]))

nodes = nodes[nodes[NODE_ID].isin(depth)].copy()
nodes["x"] = nodes[NODE_ID].map(slot)
nodes["y"] = -nodes[NODE_ID].map(depth).astype(float)

# Box width: as wide as the closest neighbour on the same level allows, capped for lone nodes
nearest_gap = nodes.groupby("y")["x"].transform(lambda xs: np.diff(np.sort(xs)).min() if len(xs) > 1 else np.inf)
nodes["half_w"] = np.minimum(0.46 * nearest_gap, 0.8)
half_h = 0.3
nodes["xmin"] = nodes["x"] - nodes["half_w"]
nodes["xmax"] = nodes["x"] + nodes["half_w"]
nodes["ymin"] = nodes["y"] - half_h
nodes["ymax"] = nodes["y"] + half_h
nodes["label"] = (
    nodes[SPLIT_RULE].fillna("").astype(str).map(lambda rule: f"{rule}\n" if rule else "")
    + nodes[N_SAMPLES].map(lambda n: "n = –" if pd.isna(n) else f"n = {n:,.0f}")
    + "\n"
    + nodes[PREDICTION].fillna("–").astype(str)
    + nodes[CLASS_SHARE].map(lambda s: "" if pd.isna(s) else f" · {s:.2f}")
)

edges = nodes[nodes["parent_key"] != ""].merge(
    nodes[[NODE_ID, "x", "y"]].rename(columns={NODE_ID: "parent_key", "x": "px", "y": "py"}), on="parent_key"
)
edges["y_top"] = edges["y"] + half_h
edges["py_bottom"] = edges["py"] - half_h
edges["lx"] = (edges["x"] + edges["px"]) / 2
edges["ly"] = (edges["y_top"] + edges["py_bottom"]) / 2
edges["branch_label"] = edges[BRANCH].fillna("").astype(str)
branch_labels = edges[edges["branch_label"] != ""]

classes = nodes[PREDICTION].dropna().astype(str).unique().tolist()
class_colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(classes)}
nodes["purity"] = pd.to_numeric(nodes[CLASS_SHARE], errors="coerce").astype(float).clip(0, 1)
inner = nodes[SPLIT_RULE].fillna("").astype(str) != ""
x_pad = nodes["half_w"].max() + 0.1

title = "Iris Species Rules · tree-classification · python · letsplot · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

plot = (
    ggplot()
    + geom_segment(aes(x="px", y="py_bottom", xend="x", yend="y_top"), data=edges, color=INK_SOFT, size=1.1)
    + geom_label(
        aes(x="lx", y="ly", label="branch_label"),
        data=branch_labels,
        fill=PAGE_BG,
        color=INK_SOFT,
        label_size=0,
        size=5.5,
        fontface="italic",
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=PREDICTION, alpha="purity", color=PREDICTION),
        data=nodes,
        size=1.4,
    )
    + geom_text(aes(x="x", y="y", label="label"), data=nodes[inner], color=INK, size=5.6, lineheight=1.25)
    + geom_text(
        aes(x="x", y="y", label="label"), data=nodes[~inner], color=INK, size=5.6, lineheight=1.25, fontface="bold"
    )
    + scale_fill_manual(values=class_colors, breaks=classes, name=PREDICTION)
    + scale_color_manual(values=class_colors, breaks=classes, name=PREDICTION)
    + scale_alpha(range=[0.12, 0.62], breaks=SHARE_KEY, name=CLASS_SHARE)
    + guides(
        color="none",
        fill=guide_legend(nrow=1),
        alpha=guide_legend(nrow=1, override_aes={"fill": INK_SOFT, "color": INK_SOFT}),
    )
    + coord_cartesian(xlim=[nodes["x"].min() - x_pad, nodes["x"].max() + x_pad], ylim=[nodes["y"].min() - 0.4, 0.4])
    + labs(title=title)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_position="bottom",
        legend_box="horizontal",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
