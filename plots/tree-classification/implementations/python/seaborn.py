""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-22
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: all eight positions, one per predicted class in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
MIN_TONE = 0.22  # fill strength of a node whose classes are evenly mixed; a pure node is 1.0
YES_ANSWER = "yes"  # the branch answer drawn on the left, as tree diagrams read the rule's true side first


def luminance(rgb):
    """WCAG relative luminance of an sRGB triple."""
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
PARENT_ID = "Parent node"  # role: parent_id
BRANCH = "Branch"  # role: branch
SPLIT_RULE = "Split rule"  # role: split_rule
N_SAMPLES = "Samples"  # role: n_samples
PREDICTION = "Predicted species"  # role: prediction
CLASS_SHARE = "Class share"  # role: class_share

# Data: replace this block with your own node table, for example df = pd.read_csv("tree_nodes.csv")
iris = load_iris()
model = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=0).fit(iris.data, iris.target)
tree = model.tree_
rows = [{NODE_ID: "n1", PARENT_ID: "", BRANCH: ""}] + [{} for _ in range(1, tree.node_count)]
for i in range(tree.node_count):
    for child, answer in ((tree.children_left[i], "yes"), (tree.children_right[i], "no")):
        if child != -1:
            rows[child] = {NODE_ID: f"n{child + 1}", PARENT_ID: f"n{i + 1}", BRANCH: answer}
    counts = tree.value[i, 0]
    rows[i][SPLIT_RULE] = (
        f"{iris.feature_names[tree.feature[i]]} ≤ {tree.threshold[i]:.2f}" if tree.children_left[i] != -1 else ""
    )
    rows[i][N_SAMPLES] = int(tree.n_node_samples[i])
    rows[i][PREDICTION] = iris.target_names[int(np.argmax(counts))]
    rows[i][CLASS_SHARE] = round(float(counts.max() / counts.sum()), 2)
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
nodes = df.drop_duplicates(subset=NODE_ID).copy()
nodes[NODE_ID] = nodes[NODE_ID].astype(str)
nodes[PARENT_ID] = nodes[PARENT_ID].fillna("").astype(str)
ids = set(nodes[NODE_ID])
nodes.loc[~nodes[PARENT_ID].isin(ids), PARENT_ID] = ""
children = {node: [] for node in nodes[NODE_ID]}
for node, parent, branch in nodes[[NODE_ID, PARENT_ID, BRANCH]].itertuples(index=False):
    if parent:
        children[parent].append((str(branch).strip().lower() != YES_ANSWER, node))
children = {node: [kid for _, kid in sorted(kids)] for node, kids in children.items()}

# Tree layout: depth-first walk with the yes child first, leaves spaced evenly, parents centred on children
depth, order, leaf_x = {}, [], {}
stack = [(root, 0) for root in reversed(nodes.loc[nodes[PARENT_ID] == "", NODE_ID].tolist())]
while stack:
    node, level = stack.pop()
    if node in depth:
        continue
    depth[node] = level
    order.append(node)
    if not children[node]:
        leaf_x[node] = len(leaf_x)
    stack.extend((kid, level + 1) for kid in reversed(children[node]))
x_pos = dict(leaf_x)
for node in reversed(order):
    if children[node]:
        x_pos[node] = np.mean([x_pos[kid] for kid in children[node]])
nodes["x"] = nodes[NODE_ID].map(x_pos)
nodes["y"] = -nodes[NODE_ID].map(depth)
nodes = nodes.dropna(subset=["x", "y"])  # nodes caught in a parent cycle have no place in a tree

# Elbow edges: down from the parent, across, then down into the child
coords = nodes.set_index(NODE_ID)[["x", "y"]]
edge_rows = []
for node, parent, branch in nodes[[NODE_ID, PARENT_ID, BRANCH]].itertuples(index=False):
    if parent in coords.index:
        (px, py), (cx, cy) = coords.loc[parent], coords.loc[node]
        mid = (py + cy) / 2
        for step, (ex, ey) in enumerate(((px, py), (px, mid), (cx, mid), (cx, cy))):
            edge_rows.append({"edge": node, "step": step, "x": ex, "y": ey, "label": branch, "mid_x": (px + cx) / 2})
edges = pd.DataFrame(edge_rows, columns=["edge", "step", "x", "y", "label", "mid_x"])

classes = nodes[PREDICTION].dropna().astype(str).unique().tolist()
class_color = {name: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_MUTED for i, name in enumerate(classes)}
floor = 1 / max(len(classes), 2)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
if len(edges):
    sns.lineplot(
        data=edges,
        x="x",
        y="y",
        units="edge",
        estimator=None,
        sort=False,
        color=INK_MUTED,
        linewidth=1.6,
        ax=ax,
        zorder=1,
    )
    for seg in edges[(edges["step"] == 1) & edges["label"].notna()].itertuples(index=False):
        ax.text(
            seg.mid_x,
            seg.y,
            str(seg.label),
            ha="center",
            va="center",
            fontsize=8,
            color=INK_SOFT,
            style="italic",
            zorder=2,
            bbox={"boxstyle": "round,pad=0.25", "fc": PAGE_BG, "ec": "none"},
        )

# Node boxes: fill in the predicted class's color, stronger the purer the node
for values in nodes.to_dict("records"):
    prediction = values[PREDICTION]
    share = values[CLASS_SHARE]
    base = to_rgb(class_color.get(str(prediction), INK_MUTED))
    tone = MIN_TONE if pd.isna(share) else MIN_TONE + (1 - MIN_TONE) * np.clip((share - floor) / (1 - floor), 0, 1)
    fill = tuple(tone * c + (1 - tone) * b for c, b in zip(base, to_rgb(PAGE_BG), strict=True))
    text_ink = DARK_INK if luminance(fill) > 0.2 else LIGHT_INK
    rule = values[SPLIT_RULE]
    count = "n = –" if pd.isna(values[N_SAMPLES]) else f"n = {int(values[N_SAMPLES])}"
    share_text = "–" if pd.isna(share) else f"{share:.2f}"
    is_leaf = pd.isna(rule) or not str(rule).strip()
    lines = [f"{prediction} · {share_text}", count] if is_leaf else [str(rule), f"{prediction} · {share_text}", count]
    ax.text(
        values["x"],
        values["y"],
        "\n".join(lines),
        ha="center",
        va="center",
        fontsize=8,
        linespacing=1.35,
        color=text_ink,
        fontweight="bold" if is_leaf else "normal",
        zorder=3,
        bbox={"boxstyle": "round,pad=0.55", "fc": fill, "ec": base, "lw": 1.4},
    )

# Style: positions come from the tree layout, so no axes or grid
ax.set_xlim(nodes["x"].min() - 0.6, nodes["x"].max() + 0.6)
ax.set_ylim(nodes["y"].min() - 0.45, nodes["y"].max() + 0.45)
ax.set_axis_off()

handles = [Patch(facecolor=color, edgecolor=color, label=name) for name, color in class_color.items()]
legend = ax.legend(
    handles=handles,
    title=f"{PREDICTION}\n(stronger fill = purer node)",
    loc="lower left",
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    borderpad=0.8,
)
legend.get_title().set_color(INK_SOFT)
for label in legend.get_texts():
    label.set_color(INK_SOFT)

title = "Iris Flower Classifier · tree-classification · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, pad=10)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
