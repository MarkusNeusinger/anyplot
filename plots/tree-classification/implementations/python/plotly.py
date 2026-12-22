""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-22
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: one hue per predicted class, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_TONE = 0.22  # fill strength of the least pure node; a pure node takes the full class color
YES_BRANCH = "yes"  # the branch answer drawn on the left
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # classes past the eighth palette hue


def hex_rgb(color):
    return np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)


def luminance(rgb):
    channels = rgb / 255
    linear = np.where(channels <= 0.04045, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    return float(linear @ [0.2126, 0.7152, 0.0722])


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
tree = model.tree_
parents = {}
for node in range(tree.node_count):
    if tree.children_left[node] >= 0:
        parents[tree.children_left[node]] = (node, YES_BRANCH)
        parents[tree.children_right[node]] = (node, "no")
rows = []
for node in range(tree.node_count):
    shares = tree.value[node][0] / tree.value[node][0].sum()
    parent, branch = parents.get(node, (None, ""))
    is_leaf = tree.children_left[node] < 0
    feature = iris.feature_names[tree.feature[node]].replace(" (cm)", "")
    rows.append(
        {
            NODE_ID: f"n{node + 1}",
            PARENT_ID: "" if parent is None else f"n{parent + 1}",
            BRANCH: branch,
            SPLIT_RULE: "" if is_leaf else f"{feature} ≤ {tree.threshold[node]:.2f} cm",
            N_SAMPLES: int(tree.n_node_samples[node]),
            PREDICTION: iris.target_names[shares.argmax()],
            CLASS_SHARE: round(float(shares.max()), 2),
        }
    )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ids = df[NODE_ID].astype(str).tolist()
id_set = set(ids)
children = {node: [] for node in ids}
roots = []
for node, parent, branch in zip(ids, df[PARENT_ID], df[BRANCH], strict=True):
    if pd.isna(parent) or str(parent) not in id_set or str(parent) == node:
        roots.append(node)
    else:
        children[str(parent)].append((0 if str(branch).strip().lower() == YES_BRANCH else 1, node))
for node in children:
    children[node] = [child for _, child in sorted(children[node], key=lambda pair: pair[0])]

# Tree layout: leaves take consecutive slots left to right (yes before no), parents sit above their children
depth, x_pos, order = {}, {}, []
stack = [(root, 0) for root in reversed(roots)]
while stack:
    node, level = stack.pop()
    if node in depth:
        continue
    depth[node] = level
    order.append(node)
    stack.extend((child, level + 1) for child in reversed(children[node]))
leaf_slot = 0
for node in order:
    if not children[node]:
        x_pos[node] = float(leaf_slot)
        leaf_slot += 1
for node in reversed(order):
    if children[node]:
        x_pos[node] = float(np.mean([x_pos[child] for child in children[node]]))

classes = list(dict.fromkeys(str(value) for value in df[PREDICTION]))
class_color = {name: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_MUTED for i, name in enumerate(classes)}
branch_of = dict(zip(ids, df[BRANCH], strict=True))
chance_share = 1 / max(len(classes), 2)
max_depth = max(depth.values())
box_w = 0.92
box_h = 0.6
page_rgb = hex_rgb(PAGE_BG)

fig = go.Figure()

# Edges: elbow connectors from the bottom of each parent to the top of each child
for node in order:
    for child in children[node]:
        x0, y0 = x_pos[node], -depth[node] - box_h / 2
        x1, y1 = x_pos[child], -depth[child] + box_h / 2
        y_mid = (y0 + y1) / 2 if depth[child] == depth[node] + 1 else y0 - 0.2
        fig.add_trace(
            go.Scatter(
                x=[x0, x0, x1, x1],
                y=[y0, y_mid, y_mid, y1],
                mode="lines",
                line=dict(color=INK_SOFT, width=2.2),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        branch = branch_of[child]
        if isinstance(branch, str) and branch.strip():
            fig.add_annotation(
                x=(x0 + x1) / 2,
                y=y_mid,
                text=branch.strip(),
                showarrow=False,
                font=dict(size=12, color=INK),
                bgcolor=PAGE_BG,
                borderpad=2,
            )

# Nodes: one filled box per node, class color mixed toward the page for less pure nodes
label_x, label_y, label_text, label_color = [], [], [], []
for record in df.to_dict("records"):
    node = str(record[NODE_ID])
    if node not in depth:
        continue
    predicted = str(record[PREDICTION])
    share = record[CLASS_SHARE]
    purity = 0.5 if pd.isna(share) else (float(share) - chance_share) / (1 - chance_share)
    tone = MIN_TONE + (1 - MIN_TONE) * float(np.clip(purity, 0, 1))
    fill_rgb = tone * hex_rgb(class_color[predicted]) + (1 - tone) * page_rgb
    fill = "#" + "".join(f"{int(v):02X}" for v in np.round(fill_rgb))
    ink = LIGHT_INK if luminance(fill_rgb) < 0.2 else DARK_INK
    cx, cy = x_pos[node], -depth[node]
    samples = "n/a" if pd.isna(record[N_SAMPLES]) else f"{int(record[N_SAMPLES]):,}"
    share_text = "n/a" if pd.isna(share) else f"{float(share):.2f}"
    rule = record[SPLIT_RULE]
    has_rule = isinstance(rule, str) and rule.strip() != ""
    lines = [f"<b>{rule}</b>"] if has_rule else [f"<b>leaf {node}</b>"]
    lines += [f"{N_SAMPLES.lower()} = {samples}", f"{predicted} · {share_text}"]
    fig.add_trace(
        go.Scatter(
            x=[cx - box_w / 2, cx + box_w / 2, cx + box_w / 2, cx - box_w / 2, cx - box_w / 2],
            y=[cy - box_h / 2, cy - box_h / 2, cy + box_h / 2, cy + box_h / 2, cy - box_h / 2],
            mode="lines",
            fill="toself",
            fillcolor=fill,
            line=dict(color=class_color[predicted], width=2.5),
            hoveron="fills",
            hoverinfo="text",
            text=f"{node}: {predicted}, {CLASS_SHARE.lower()} {share_text}, {samples} samples"
            + (f"<br>rule: {rule}" if has_rule else ""),
            legendgroup=predicted,
            showlegend=False,
        )
    )
    label_x.append(cx)
    label_y.append(cy)
    label_text.append("<br>".join(lines))
    label_color.append(ink)

fig.add_trace(
    go.Scatter(
        x=label_x,
        y=label_y,
        mode="text",
        text=label_text,
        textfont=dict(size=12, color=label_color),
        hoverinfo="skip",
        showlegend=False,
    )
)

# Legend: one entry per predicted class in its full color
for predicted in classes:
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker=dict(symbol="square", size=16, color=class_color[predicted], line=dict(color=INK_SOFT, width=1)),
            name=predicted,
            legendgroup=predicted,
        )
    )

# Style
title = "Iris Species Rules · tree-classification · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=30, r=30, t=60, b=20),
    title=dict(text=title, font=dict(size=round(16 * min(1, 67 / len(title))), color=INK), x=0.5, xanchor="center"),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(visible=False, range=[-box_w / 2 - 0.08, leaf_slot - 1 + box_w / 2 + 0.08]),
    yaxis=dict(visible=False, range=[-max_depth - box_h / 2 - 0.08, box_h / 2 + 0.08]),
    legend=dict(
        title=dict(text=f"{PREDICTION}<br><sup>stronger tone = purer node</sup>", font=dict(size=12, color=INK)),
        font=dict(size=12, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        x=0.01,
        y=0.02,
        xanchor="left",
        yanchor="bottom",
    ),
    hoverlabel=dict(bgcolor=ELEVATED_BG, font=dict(color=INK)),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
