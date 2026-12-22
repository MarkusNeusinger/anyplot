""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: one hue per predicted class, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WIDTH, HEIGHT, MARGIN = 3200, 1800, 40
MIN_TONE = 0.28  # tone of a node whose classes are evenly mixed; a pure node is drawn at full color
YES = "yes"  # the branch answer whose child goes on the left


def blend(base, color, amount):
    """Mix two hex colors: amount 0 gives base, 1 gives color."""
    rgb = [int(base[i : i + 2], 16) * (1 - amount) + int(color[i : i + 2], 16) * amount for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c):02X}" for c in rgb)


def luminance(color):
    """WCAG relative luminance of a hex color."""
    lin = [
        (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
        for c in (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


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
node_parent, node_branch = {}, {}
for node in range(fitted.node_count):
    for child, answer in ((fitted.children_left[node], "yes"), (fitted.children_right[node], "no")):
        if child >= 0:
            node_parent[child], node_branch[child] = f"n{node + 1}", answer
class_weights = fitted.value[:, 0, :]
df = pd.DataFrame(
    {
        NODE_ID: [f"n{node + 1}" for node in range(fitted.node_count)],
        PARENT_ID: [node_parent.get(node, "") for node in range(fitted.node_count)],
        BRANCH: [node_branch.get(node, "") for node in range(fitted.node_count)],
        SPLIT_RULE: [
            f"{iris.feature_names[fitted.feature[node]].removesuffix(' (cm)')} <= {fitted.threshold[node]:.2f} cm"
            if fitted.children_left[node] >= 0
            else ""
            for node in range(fitted.node_count)
        ],
        N_SAMPLES: fitted.n_node_samples,
        PREDICTION: iris.target_names[class_weights.argmax(axis=1)],
        CLASS_SHARE: (class_weights.max(axis=1) / class_weights.sum(axis=1)).round(2),
    }
)

# Plot: tree layout computed from the parent links in df (no axes: positions are not data)
nodes = df.copy()
for column in (NODE_ID, PARENT_ID, BRANCH, PREDICTION):
    nodes[column] = nodes[column].astype(object).where(nodes[column].notna(), "").astype(str).str.strip()
nodes = nodes.drop_duplicates(NODE_ID)  # a node id names one box
known = set(nodes[NODE_ID])
children = {node: [] for node in nodes[NODE_ID]}
roots = []
for node, parent, answer in zip(nodes[NODE_ID], nodes[PARENT_ID], nodes[BRANCH], strict=True):
    if parent and parent in known and parent != node:
        children[parent].append((answer.lower() != YES, node))
    else:
        roots.append(node)
children = {node: [child for _, child in sorted(kids)] for node, kids in children.items()}  # yes child on the left

# Depth-first walk, yes branch first: leaves take consecutive slots, parents sit above their children
depth, slot, order, stack = {}, {}, [], [(root, 0) for root in reversed(roots)]
while stack:
    node, level = stack.pop()
    depth[node] = level
    order.append(node)
    stack.extend((child, level + 1) for child in reversed(children[node]))
leaf_count = 0
for node in order:
    if not children[node]:
        slot[node] = leaf_count + 0.5
        leaf_count += 1
for node in sorted(order, key=depth.get, reverse=True):
    if children[node]:
        slot[node] = float(np.mean([slot[child] for child in children[node]]))
max_depth = max(depth.values())

# Class colors, stronger tone for purer nodes
classes = list(dict.fromkeys(nodes[PREDICTION]))
# past the eighth class the palette ends: further classes take the muted "other" anchor, never a recycled hue
class_color = {name: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_MUTED for i, name in enumerate(classes)}
floor_share = 1 / max(len(classes), 2)
info = nodes.set_index(NODE_ID)
fill = {}
for node in order:
    share = info.at[node, CLASS_SHARE]
    purity = 0.0 if pd.isna(share) else float(np.clip((share - floor_share) / (1 - floor_share), 0, 1))
    fill[node] = blend(PAGE_BG, class_color[str(info.at[node, PREDICTION])], MIN_TONE + (1 - MIN_TONE) * purity)

# Pixel geometry: one leaf slot per leaf, boxes and text scaled to the slot width
title = "Iris Species Rules · tree-classification · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))
legend_size = 44
plot_px_w = WIDTH - 2 * MARGIN
plot_px_h = HEIGHT - 2 * MARGIN - 1.2 * (title_size + legend_size) - 30

# Per-node text: inner nodes show the rule, leaves the class, all show counts and share
labels = {}
for node in order:
    count = info.at[node, N_SAMPLES]
    share = info.at[node, CLASS_SHARE]
    count_text = "n = –" if pd.isna(count) else f"n = {int(count)}"
    share_text = "share –" if pd.isna(share) else f"share {share:.2f}"
    rule = info.at[node, SPLIT_RULE]
    if children[node] and isinstance(rule, str) and rule.strip():
        labels[node] = [rule, count_text, f"{info.at[node, PREDICTION]} · {share_text}"]
    else:
        labels[node] = [str(info.at[node, PREDICTION]), count_text, share_text]

# Box width fills most of a leaf slot; the font fits the longest text line into it (about 0.6 em per glyph)
slot_px = plot_px_w / leaf_count
box_px = 0.92 * slot_px
longest = max(len(text) for lines in labels.values() for text in lines)
font_px = round(min(40, 0.88 * box_px / (0.6 * longest)))
x_lo, x_hi = 0.0, float(leaf_count)
y_lo, y_hi = -max_depth - 0.42, 0.42
px_x = (x_hi - x_lo) / plot_px_w  # data units per pixel
px_y = (y_hi - y_lo) / plot_px_h
box_h = min(0.6, 5.2 * font_px * px_y)
line_step = 1.35 * font_px * px_y
nudge = (font_px * px_x, font_px * px_y)  # pygal prints a value one font size right of and below its point

# Series order: edges, edge labels, then nodes; the purest node of each class carries the legend entry
key_node = {
    name: max(
        (n for n in order if str(info.at[n, PREDICTION]) == name),
        key=lambda n: info.at[n, CLASS_SHARE] if pd.notna(info.at[n, CLASS_SHARE]) else -1,
    )
    for name in classes
}
node_order = sorted(
    order, key=lambda n: (classes.index(str(info.at[n, PREDICTION])), key_node[str(info.at[n, PREDICTION])] != n)
)
text_color = {
    node: DARK_INK
    if (luminance(fill[node]) + 0.05) ** 2 > (luminance(DARK_INK) + 0.05) * (luminance(LIGHT_INK) + 0.05)
    else LIGHT_INK
    for node in order
}

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, INK_MUTED, *[fill[node] for node in node_order], DARK_INK, LIGHT_INK),
    value_colors=(INK_SOFT, INK_SOFT, *[INK for _ in node_order], DARK_INK, LIGHT_INK),
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=legend_size,
    value_font_size=font_px,
    stroke_width="inherit",  # each path takes the width its series' stroke_style sets
    stroke_width_hover="inherit",
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",  # boxes are strokes: full opacity keeps them the color of their legend swatches
    stroke_opacity_hover="1",
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    style=style,
    title=title,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(x_lo, x_hi),
    range=(y_lo, y_hi),
    include_x_axis=False,
    legend_at_bottom=True,
    # pygal reserves a legend row per column-full of series, untitled ones included: half the series per row keeps it to one
    legend_at_bottom_columns=-(-(len(order) + 4) // 2),
    legend_box_size=40,
    print_values=True,
    allow_interruptions=True,
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text.value { text-anchor: middle; }"],
)

# Edges from the bottom of each parent box to the top of each child box
edges, edge_labels = [], []
for node in order:
    for child in children[node]:
        top = (slot[child], -depth[child] + box_h / 2)
        bottom = (slot[node], -depth[node] - box_h / 2)
        edges += [bottom, top, None]
        answer = info.at[child, BRANCH]
        if answer:
            side = -1 if answer.lower() == YES else 1
            mid_x = (top[0] + bottom[0]) / 2 + side * 3.2 * font_px * px_x
            mid_y = (top[1] + bottom[1]) / 2
            edge_labels.append({"value": (mid_x - nudge[0], mid_y + nudge[1]), "formatter": lambda _, a=answer: a})
chart.add(None, edges, show_dots=False, stroke_style={"width": 5, "linecap": "round"})
chart.add(None, edge_labels, stroke=False, dots_size=0)

# Each node: a thick vertical stroke draws the box; zero-size dots carry its text lines, one series per ink
text_points = {DARK_INK: [], LIGHT_INK: []}
for node in node_order:
    cx, cy = slot[node], -depth[node]
    text_points[text_color[node]] += [
        {
            "value": (cx - nudge[0], cy + line_step * (1 - i) + nudge[1] - 0.35 * font_px * px_y),
            "formatter": lambda _, t=text: t,
        }
        for i, text in enumerate(labels[node])
    ]
    chart.add(
        str(info.at[node, PREDICTION]) if key_node[str(info.at[node, PREDICTION])] == node else None,
        [(cx, cy - box_h / 2), (cx, cy + box_h / 2)],
        show_dots=False,
        stroke_style={"width": box_px, "linecap": "butt"},
    )
for ink in (DARK_INK, LIGHT_INK):
    chart.add(None, text_points[ink], stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
