"""anyplot.ai
tree-classification: Fitted Classification Tree Diagram with Split Rules
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Created: 2026-12-22
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.datasets import load_wine
from sklearn.tree import DecisionTreeClassifier


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: all eight positions, one per predicted class in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_OPACITY = 0.22  # fill opacity of a node whose classes are evenly mixed
BOX_FILL = 0.9  # share of the free horizontal space between neighbours a box takes
YES = "yes"  # the branch answer drawn on the left, as the spec's branch values define it


def luminance(hex_color):
    """WCAG relative luminance of a hex colour."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    rgb = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(rgb @ [0.2126, 0.7152, 0.0722])


# Columns: set these to your table's column names
NODE_ID = "Node"  # role: node_id
PARENT_ID = "Parent node"  # role: parent_id
BRANCH = "Branch"  # role: branch
SPLIT_RULE = "Split rule"  # role: split_rule
N_SAMPLES = "Samples"  # role: n_samples
PREDICTION = "Predicted cultivar"  # role: prediction
CLASS_SHARE = "Class share"  # role: class_share

# Data: replace this block with your own table, for example df = pd.read_csv("tree_nodes.csv")
wine = load_wine()
cultivars = np.array(["Barolo", "Grignolino", "Barbera"])
features = [
    name.replace("od280/od315_of_diluted_wines", "OD280/OD315").replace("_", " ") for name in wine.feature_names
]
tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=5, random_state=42).fit(wine.data, wine.target).tree_
rows = []
for i in range(tree.node_count):
    shares = tree.value[i][0] / tree.value[i][0].sum()
    is_split = tree.children_left[i] >= 0
    rows.append(
        {
            NODE_ID: f"n{i + 1}",
            SPLIT_RULE: f"{features[tree.feature[i]]} ≤ {tree.threshold[i]:.2f}" if is_split else "",
            N_SAMPLES: int(tree.n_node_samples[i]),
            PREDICTION: cultivars[shares.argmax()],
            CLASS_SHARE: round(float(shares.max()), 2),
        }
    )
    for child, answer in ((tree.children_left[i], "yes"), (tree.children_right[i], "no")):
        if child >= 0:
            rows[-1].setdefault("kids", []).append((child, answer))
links = {f"n{child + 1}": (row[NODE_ID], answer) for row in rows for child, answer in row.pop("kids", [])}
df = pd.DataFrame(rows)
df[PARENT_ID] = df[NODE_ID].map(lambda node: links.get(node, ("", ""))[0])
df[BRANCH] = df[NODE_ID].map(lambda node: links.get(node, ("", ""))[1])
df = df[[NODE_ID, PARENT_ID, BRANCH, SPLIT_RULE, N_SAMPLES, PREDICTION, CLASS_SHARE]]

# Plot: reads only df and the constants above
# Tree layout: the yes child goes left, leaves take consecutive slots, a parent sits over its children
nodes = df.assign(_no=df[BRANCH].astype("string").ne(YES)).sort_values("_no", kind="stable")
has_parent = nodes[PARENT_ID].notna() & nodes[PARENT_ID].astype("string").str.len().gt(0)
children = nodes[has_parent].groupby(PARENT_ID, sort=False)[NODE_ID].apply(list).to_dict()
depth, slot, leaf_count = {}, {}, 0
stack = list(reversed(nodes.loc[~has_parent, NODE_ID].tolist()))
for root in stack:
    depth[root] = 0
while stack:
    node = stack.pop()
    kids = [kid for kid in children.get(node, []) if kid not in depth]
    for kid in kids:
        depth[kid] = depth[node] + 1
    stack.extend(reversed(kids))
    if not kids:
        slot[node] = leaf_count
        leaf_count += 1
for node in sorted(depth, key=depth.get, reverse=True):
    if node not in slot:
        slot[node] = float(np.mean([slot[kid] for kid in children[node] if kid in slot]))

placed = df[df[NODE_ID].isin(slot)].drop_duplicates(NODE_ID)
layout = pd.DataFrame(
    {
        "node": placed[NODE_ID].to_numpy(),
        "parent": placed[PARENT_ID].astype("string").to_numpy(),
        "answer": placed[BRANCH].astype("string").fillna("").to_numpy(),
        "rule": placed[SPLIT_RULE].astype("string").fillna("").to_numpy(),
        "samples": pd.to_numeric(placed[N_SAMPLES]).to_numpy(dtype=float),
        "prediction": placed[PREDICTION].astype("string").to_numpy(),
        "share": pd.to_numeric(placed[CLASS_SHARE]).to_numpy(dtype=float),
    }
)
layout["x"] = layout["node"].map(slot)
layout["depth"] = layout["node"].map(depth)
layout["is_split"] = layout["rule"].str.len().gt(0).astype(bool)

# Box width: as wide as the closest neighbour on the same level allows
gaps = layout.sort_values("x").groupby("depth")["x"].diff()
level_gap = gaps.groupby(layout["depth"]).min().reindex(layout["depth"].unique()).fillna(2.0).clip(upper=2.0)
half_width = layout["depth"].map(level_gap) * BOX_FILL / 2
layout["x0"], layout["x1"] = layout["x"] - half_width, layout["x"] + half_width
layout["y0"], layout["y1"] = layout["depth"] - 0.33, layout["depth"] + 0.33

# Node colour: predicted class, stronger for purer nodes; text ink chosen on the blended fill
classes = list(dict.fromkeys(layout["prediction"].dropna()))
class_color = dict(zip(classes, IMPRINT_PALETTE, strict=False))
share_floor = 1 / max(len(classes), 2)
shares = layout["share"]
layout["opacity"] = (MIN_OPACITY + (1 - MIN_OPACITY) * ((shares - share_floor) / (1 - share_floor)).clip(0, 1)).fillna(
    MIN_OPACITY
)
page_rgb = np.array([int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)])
text_colors = []
for prediction, alpha in zip(layout["prediction"], layout["opacity"], strict=True):
    hex_color = class_color.get(prediction, INK_SOFT)
    fill_rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)])
    blended = "#" + "".join(f"{round(c):02X}" for c in alpha * fill_rgb + (1 - alpha) * page_rgb)
    fill_lum = luminance(blended)
    dark_contrast = (fill_lum + 0.05) / (luminance(DARK_INK) + 0.05)
    light_contrast = (luminance(LIGHT_INK) + 0.05) / (fill_lum + 0.05)
    text_colors.append(DARK_INK if dark_contrast >= light_contrast else LIGHT_INK)
layout["text_color"] = text_colors

# Node text: the rule in bold on inner nodes, the prediction in bold on leaves, the counts below
share_text = shares.map(lambda value: "share –" if pd.isna(value) else f"share {value:.2f}").astype(str)
count_text = layout["samples"].map(lambda value: "n = –" if pd.isna(value) else f"n = {value:,.0f}").astype(str)
prediction_text = layout["prediction"].fillna("–").astype(str)
layout["head"] = np.where(layout["is_split"], layout["rule"].astype(str), prediction_text)
layout["body"] = np.where(
    layout["is_split"], count_text + "  ·  " + prediction_text + "  ·  " + share_text, count_text + "  ·  " + share_text
)
layout["head_y"] = layout["depth"] - 0.11
layout["body_y"] = layout["depth"] + 0.13

# Edges from the bottom of each parent to the top of each child, with the branch answer beside them
position = layout.set_index("node")
edges = layout[layout["parent"].isin(position.index)].copy()
edges["px"] = edges["parent"].map(position["x"])
edges["py"] = edges["parent"].map(position["y1"])
edges["label_x"] = (edges["px"] + edges["x"]) / 2 + np.where(edges["answer"] == YES, -0.3, 0.3)
edges["label_y"] = (edges["py"] + edges["y0"]) / 2 - 0.08

x_scale = alt.Scale(domain=[layout["x0"].min() - 0.05, layout["x1"].max() + 0.05], nice=False, zero=False)
y_scale = alt.Scale(domain=[layout["y0"].min() - 0.05, layout["y1"].max() + 0.05], reverse=True, nice=False, zero=False)
x_enc = alt.X("x0:Q", scale=x_scale, axis=None)
y_enc = alt.Y("y0:Q", scale=y_scale, axis=None)

edge_lines = (
    alt.Chart(edges)
    .mark_rule(color=INK_SOFT, strokeWidth=1.6)
    .encode(x=alt.X("px:Q", scale=x_scale, axis=None), y=alt.Y("py:Q", scale=y_scale, axis=None), x2="x:Q", y2="y0:Q")
)
edge_labels = (
    alt.Chart(edges)
    .mark_text(fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(
        x=alt.X("label_x:Q", scale=x_scale, axis=None), y=alt.Y("label_y:Q", scale=y_scale, axis=None), text="answer:N"
    )
)
boxes = (
    alt.Chart(layout)
    .mark_rect(cornerRadius=6, strokeWidth=1.8)
    .encode(
        x=x_enc,
        x2="x1:Q",
        y=y_enc,
        y2="y1:Q",
        color=alt.Color(
            "prediction:N",
            title=PREDICTION,
            scale=alt.Scale(domain=classes, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="top-right", offset=4, symbolType="square", symbolSize=260),
        ),
        stroke=alt.Color("prediction:N", scale=alt.Scale(domain=classes, range=IMPRINT_PALETTE), legend=None),
        opacity=alt.Opacity(
            "share:Q",
            title=CLASS_SHARE,
            scale=alt.Scale(domain=[share_floor, 1], range=[MIN_OPACITY, 1], clamp=True),
            legend=alt.Legend(
                orient="top-left", offset=4, symbolType="square", symbolSize=260, tickCount=4, symbolFillColor=INK_SOFT
            ),
        ),
        tooltip=[
            alt.Tooltip("rule:N", title=SPLIT_RULE),
            alt.Tooltip("samples:Q", title=N_SAMPLES),
            alt.Tooltip("prediction:N", title=PREDICTION),
            alt.Tooltip("share:Q", title=CLASS_SHARE, format=".2f"),
        ],
    )
)
heads = (
    alt.Chart(layout)
    .mark_text(fontSize=12, fontWeight="bold", baseline="middle")
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("head_y:Q", scale=y_scale, axis=None),
        text="head:N",
        color=alt.Color("text_color:N", scale=None),
    )
)
bodies = (
    alt.Chart(layout)
    .mark_text(fontSize=10, baseline="middle")
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("body_y:Q", scale=y_scale, axis=None),
        text="body:N",
        color=alt.Color("text_color:N", scale=None),
    )
)

title = "Wine Cultivar Classifier · tree-classification · python · altair · anyplot.ai"
chart = (
    alt.layer(edge_lines, edge_labels, boxes, heads, bodies)
    .resolve_scale(color="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=max(11, round(16 * min(1, 67 / len(title)))), anchor="middle", offset=12),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, fontWeight="bold")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        direction="horizontal",
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
