""" anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from sklearn.datasets import load_iris
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: one hue per predicted class, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


# Constants
YES_ANSWER = "yes"  # the branch answer drawn on the left, as the spec's yes/no branches


def blend(base, color, share):
    """The hex `share` of the way from `base` to `color` (0 to 1), mixed in sRGB."""
    return "#" + "".join(
        f"{round(int(base[i : i + 2], 16) * (1 - share) + int(color[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(color):
    """WCAG relative luminance of a hex colour."""
    rgb = np.array([int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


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
feature_names = ["sepal length", "sepal width", "petal length", "petal width"]
model = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=42).fit(iris.data, iris.target)
nodes = model.tree_
links = {}
for i in range(nodes.node_count):
    if nodes.children_left[i] >= 0:
        links[nodes.children_left[i]] = (f"n{i + 1}", "yes")
        links[nodes.children_right[i]] = (f"n{i + 1}", "no")
records = []
for i in range(nodes.node_count):
    counts = nodes.value[i][0] * nodes.n_node_samples[i]
    is_leaf = nodes.children_left[i] < 0
    parent, branch = links.get(i, ("", ""))
    records.append(
        {
            NODE_ID: f"n{i + 1}",
            PARENT_ID: parent,
            BRANCH: branch,
            SPLIT_RULE: "" if is_leaf else f"{feature_names[nodes.feature[i]]} ≤ {nodes.threshold[i]:.2f} cm",
            N_SAMPLES: int(nodes.n_node_samples[i]),
            PREDICTION: iris.target_names[int(np.argmax(counts))],
            CLASS_SHARE: round(float(counts.max() / counts.sum()), 3),
        }
    )
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
ids = df[NODE_ID].astype(str).tolist()
parents = df[PARENT_ID].fillna("").astype(str).tolist()
branches = df[BRANCH].fillna("").astype(str).str.lower().tolist()

# Tree layout: yes child left of its no sibling, leaves spaced one unit apart, parents centred over children
children = {}
for node, parent, branch in zip(ids, parents, branches, strict=True):
    if parent:
        children.setdefault(parent, []).append((branch != YES_ANSWER, node))
children = {parent: [node for _, node in sorted(kids)] for parent, kids in children.items()}
root = next(node for node, parent in zip(ids, parents, strict=True) if parent not in ids)
depth = {root: 0}
x_pos = {}
visit_order = []
stack = [root]
while stack:
    node = stack.pop()
    visit_order.append(node)
    kids = children.get(node, [])
    for kid in kids:
        depth[kid] = depth[node] + 1
    stack.extend(reversed(kids))
    if not kids:
        x_pos[node] = float(len(x_pos))
for node in reversed(visit_order):
    if node in children:
        x_pos[node] = float(np.mean([x_pos[kid] for kid in children[node]]))

# Node fill: class hue, from a pale tint at chance level to the full hue for a pure node
classes = list(df[PREDICTION].dropna().astype(str).unique())
class_color = dict(zip(classes, IMPRINT_PALETTE, strict=False))
chance = 1 / max(len(classes), 2)
plot_df = df.copy()
plot_df["x"] = [x_pos.get(node, np.nan) for node in ids]
plot_df["y"] = [-depth.get(node, np.nan) for node in ids]
plot_df = plot_df.dropna(subset=["x", "y"])
purity = ((plot_df[CLASS_SHARE].astype(float) - chance) / (1 - chance)).clip(0, 1)
plot_df["hue"] = [class_color.get(str(c), INK_SOFT) for c in plot_df[PREDICTION]]
plot_df["fill"] = [
    blend(PAGE_BG, hue, 0.22 + 0.78 * t) if np.isfinite(t) else PAGE_BG
    for hue, t in zip(plot_df["hue"], purity, strict=True)
]
# Label ink: whichever of the two inks contrasts more with the node's fill
plot_df["label_ink"] = [
    DARK_INK
    if (luminance(fill) + 0.05) ** 2 > (luminance(DARK_INK) + 0.05) * (luminance(LIGHT_INK) + 0.05)
    else LIGHT_INK
    for fill in plot_df["fill"]
]
is_inner = plot_df[SPLIT_RULE].fillna("").astype(str).str.len() > 0
plot_df["rule"] = plot_df[SPLIT_RULE].fillna("").astype(str)
plot_df["details"] = [
    f"{prediction} · {share:.2f}\nn = {n:,.0f}"
    for prediction, share, n in zip(
        plot_df[PREDICTION].astype(str),
        plot_df[CLASS_SHARE].astype(float),
        plot_df[N_SAMPLES].astype(float),
        strict=True,
    )
]
BOX_W, BOX_H = 0.86, 0.56
plot_df["rule_y"] = plot_df["y"] + 0.13
plot_df["details_y"] = np.where(is_inner, plot_df["y"] - 0.09, plot_df["y"])

# Elbow edges from the parent's bottom to the child's top, with the branch answer on the crossbar
edges = []
for node, parent, branch in zip(ids, parents, branches, strict=True):
    if parent and node in x_pos and parent in x_pos:
        px, py, cx, cy = x_pos[parent], -depth[parent], x_pos[node], -depth[node]
        mid = (py - BOX_H / 2 + cy + BOX_H / 2) / 2
        edges.append(
            {
                "xs": [px, px, cx, cx],
                "ys": [py - BOX_H / 2, mid, mid, cy + BOX_H / 2],
                "lx": (px + cx) / 2 + (cx - px) * 0.35,
                "ly": mid,
                "label": branch,
            }
        )
edge_df = pd.DataFrame(edges, columns=["xs", "ys", "lx", "ly", "label"])

max_depth = max(depth.values())
title = "tree-classification · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    x_range=Range1d(-0.55, max(x_pos.values()) + 0.55),
    y_range=Range1d(-max_depth - BOX_H / 2 - 0.08, BOX_H / 2 + 0.08),
    min_border_bottom=60,
    min_border_left=60,
    min_border_top=130,
    min_border_right=60,
)

p.multi_line(xs="xs", ys="ys", source=ColumnDataSource(edge_df), line_color=INK_SOFT, line_width=5)
p.add_layout(
    LabelSet(
        x="lx",
        y="ly",
        text="label",
        source=ColumnDataSource(edge_df),
        text_font_size="30pt",
        text_font_style="italic",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
        background_fill_color=PAGE_BG,
        border_line_color=None,
    )
)

legend_items = []
boxes = []
for cls in classes:
    rows = plot_df[plot_df[PREDICTION].astype(str) == cls].reset_index(drop=True)
    if rows.empty:
        continue
    box = p.rect(
        x="x",
        y="y",
        width=BOX_W,
        height=BOX_H,
        source=ColumnDataSource(rows),
        fill_color="fill",
        line_color="hue",
        line_width=5,
    )
    boxes.append(box)
    purest = int(np.nan_to_num(rows[CLASS_SHARE].to_numpy(dtype=float), nan=-1.0).argmax())
    legend_items.append(LegendItem(label=cls, renderers=[box], index=purest))

labels = ColumnDataSource(plot_df)
p.text(
    x="x",
    y="rule_y",
    text="rule",
    source=labels,
    text_color="label_ink",
    text_font_size="30pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
)
p.text(
    x="x",
    y="details_y",
    text="details",
    source=labels,
    text_color="label_ink",
    text_font_size="28pt",
    text_align="center",
    text_baseline="middle",
    text_line_height=1.3,
)

p.add_tools(
    HoverTool(
        renderers=boxes,
        tooltips=[
            (SPLIT_RULE, f"@{{{SPLIT_RULE}}}"),
            (N_SAMPLES, f"@{{{N_SAMPLES}}}"),
            (PREDICTION, f"@{{{PREDICTION}}}"),
            (CLASS_SHARE, f"@{{{CLASS_SHARE}}}{{0.00}}"),
        ],
    )
)

legend = Legend(items=legend_items, title=f"{PREDICTION} (stronger tone = purer node)", location="top_right")
p.add_layout(legend)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.axis.visible = False
p.grid.visible = False
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 50
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 24
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
