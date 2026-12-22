""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-22
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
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

# Imprint palette: all eight positions, one per predicted class in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"  # the two inks a label on a fill chooses from
MIN_TONE = 0.22  # weight of the class color in the fill of a node whose classes are fully mixed
YES_BRANCH = "yes"  # the branch answer drawn on the left


def relative_luminance(rgb):
    """WCAG relative luminance of an sRGB triple in 0..1."""
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
NODE = "Node"  # role: node_id
PARENT = "Parent node"  # role: parent_id
BRANCH = "Branch"  # role: branch
RULE = "Split rule"  # role: split_rule
SAMPLES = "Samples"  # role: n_samples
PREDICTION = "Predicted species"  # role: prediction
SHARE = "Class share"  # role: class_share

# Data: replace this block with your own table, for example df = pd.read_csv("tree_nodes.csv")
iris = load_iris()
model = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=42).fit(iris.data, iris.target)
tree = model.tree_
rows = []
for i in range(tree.node_count):
    counts = tree.value[i, 0] / tree.value[i, 0].sum()
    is_inner = tree.children_left[i] != -1
    rows.append(
        {
            NODE: f"n{i + 1}",
            RULE: f"{iris.feature_names[tree.feature[i]]} <= {tree.threshold[i]:.2f}" if is_inner else None,
            SAMPLES: int(tree.n_node_samples[i]),
            PREDICTION: iris.target_names[int(np.argmax(counts))],
            SHARE: round(float(counts.max()), 3),
        }
    )
links = {}
for i in range(tree.node_count):
    if tree.children_left[i] != -1:
        links[tree.children_left[i]] = (f"n{i + 1}", "yes")
        links[tree.children_right[i]] = (f"n{i + 1}", "no")
for i, row in enumerate(rows):
    row[PARENT], row[BRANCH] = links.get(i, (None, None))
df = pd.DataFrame(rows)[[NODE, PARENT, BRANCH, RULE, SAMPLES, PREDICTION, SHARE]]

# Plot: the layout comes from the parent links in df, yes child always on the left
node_ids = df[NODE].astype(str).tolist()
parent_of = dict(zip(node_ids, df[PARENT].astype("string").fillna("").tolist(), strict=True))
branch_of = dict(zip(node_ids, df[BRANCH].astype("string").fillna("").str.lower().tolist(), strict=True))
children = {node: [] for node in node_ids}
for node in node_ids:
    if parent_of[node] in children:
        children[parent_of[node]].append(node)
for node in node_ids:
    children[node].sort(key=lambda child: branch_of[child] != YES_BRANCH)
roots = [node for node in node_ids if parent_of[node] not in children]

# Depth-first walk from the root: leaves take consecutive slots, depth counts the levels
depth, x_pos, walk, leaf_slot = {}, {}, [], 0
stack = [(root, 0) for root in reversed(roots)]
while stack:
    node, level = stack.pop()
    depth[node] = level
    walk.append(node)
    if children[node]:
        stack.extend((child, level + 1) for child in reversed(children[node]))
    else:
        x_pos[node] = leaf_slot
        leaf_slot += 1
for node in reversed(walk):
    if children[node]:
        x_pos[node] = np.mean([x_pos[child] for child in children[node]])

classes = df[PREDICTION].dropna().astype(str).unique().tolist()
class_color = dict(zip(classes, IMPRINT_PALETTE, strict=False))
chance_share = 1 / max(len(classes), 2)
max_depth = max(depth.values())
n_leaves = max(leaf_slot, 1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.03)

# Edges first, so the node boxes sit on top of their ends
for node in node_ids:
    parent = parent_of[node]
    if parent not in children:
        continue
    x0, y0, x1, y1 = x_pos[parent], -depth[parent], x_pos[node], -depth[node]
    ax.plot([x0, x1], [y0, y1], color=INK_SOFT, linewidth=1.4, zorder=1, solid_capstyle="round")
    if branch_of[node]:
        ax.text(
            (x0 + x1) / 2,
            (y0 + y1) / 2,
            branch_of[node],
            ha="center",
            va="center",
            fontsize=8,
            fontstyle="italic",
            color=INK_SOFT,
            bbox={"boxstyle": "round,pad=0.25", "facecolor": PAGE_BG, "edgecolor": "none"},
            zorder=2,
        )

# Nodes: fill in the class color, stronger for purer nodes, label ink chosen by the fill
page_rgb = np.array(to_rgb(PAGE_BG))
for node, rule, n_samples, predicted, share in zip(
    node_ids, df[RULE], df[SAMPLES], df[PREDICTION], df[SHARE], strict=True
):
    base = class_color.get(str(predicted), INK_MUTED) if pd.notna(predicted) else INK_MUTED
    purity = 0.0 if pd.isna(share) else float(np.clip((share - chance_share) / (1 - chance_share), 0, 1))
    tone = MIN_TONE + (1 - MIN_TONE) * purity
    fill = tone * np.array(to_rgb(base)) + (1 - tone) * page_rgb
    ink = DARK_INK if relative_luminance(fill) > 0.2 else LIGHT_INK
    lines = [str(rule).replace("<=", "≤")] if children[node] and pd.notna(rule) and str(rule) else []
    lines += [f"{n_samples:,.0f} samples", f"{predicted} · {share:.2f}"]
    ax.text(
        x_pos[node],
        -depth[node],
        "\n".join(lines),
        ha="center",
        va="center",
        fontsize=8,
        color=ink,
        linespacing=1.35,
        bbox={"boxstyle": "round,pad=0.55", "facecolor": fill, "edgecolor": base, "linewidth": 1.6},
        zorder=3,
    )

# Legend: one entry per predicted class at full tone
handles = [Patch(color=class_color.get(c, INK_MUTED), label=c) for c in classes]
legend = ax.legend(
    handles=handles,
    title=f"{PREDICTION} · {SHARE.lower()}\n(stronger tone = purer node)",
    loc="lower left",
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    borderpad=0.8,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.6)
plt.setp(legend.get_texts(), color=INK_SOFT)
legend.get_title().set_color(INK)

# Style: tree layout positions, so no axes or grid
title = "Iris Species Rules · tree-classification · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=14)
ax.set_xlim(-0.75, n_leaves - 0.25)
ax.set_ylim(-max_depth - 0.45, 0.45)
ax.axis("off")

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
