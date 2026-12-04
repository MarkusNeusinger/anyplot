""" anyplot.ai
network-hierarchical: Hierarchical Network Graph with Tree Layout
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per level in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
NODE_ID = "Node ID"  # role: node
LABEL = "Label"  # role: label
PARENT = "Parent ID"  # role: parent
LEVEL = "Level"  # role: level
TIER = "Role"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("org.csv")
# Organizational chart: 25 employees across 4 management levels (root has no parent)
rows = [
    (0, "CEO", None, 0, "Executive"),
    (1, "VP Eng", 0, 1, "VP"),
    (2, "VP Sales", 0, 1, "VP"),
    (3, "VP Mkt", 0, 1, "VP"),
    (4, "VP Ops", 0, 1, "VP"),
    (5, "Frontend", 1, 2, "Director"),
    (6, "Backend", 1, 2, "Director"),
    (7, "East", 2, 2, "Director"),
    (8, "West", 2, 2, "Director"),
    (9, "Digital", 3, 2, "Director"),
    (10, "Brand", 3, 2, "Director"),
    (11, "Logistics", 4, 2, "Director"),
    (12, "Facilities", 4, 2, "Director"),
    (13, "UI", 5, 3, "Manager"),
    (14, "UX", 5, 3, "Manager"),
    (15, "API", 6, 3, "Manager"),
    (16, "NE", 7, 3, "Manager"),
    (17, "SE", 7, 3, "Manager"),
    (18, "NW", 8, 3, "Manager"),
    (19, "Social", 9, 3, "Manager"),
    (20, "Content", 9, 3, "Manager"),
    (21, "PR", 10, 3, "Manager"),
    (22, "Design", 10, 3, "Manager"),
    (23, "Supply", 11, 3, "Manager"),
    (24, "Office", 12, 3, "Manager"),
]
df = pd.DataFrame(rows, columns=[NODE_ID, LABEL, PARENT, LEVEL, TIER])
df[PARENT] = df[PARENT].astype("Int64")

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Tree layout: leaves get one slot each, a parent sits above the middle of its subtree
children = {node: df.loc[df[PARENT] == node, NODE_ID].tolist() for node in df[NODE_ID]}
order = df.loc[~df[PARENT].isin(df[NODE_ID]), NODE_ID].tolist()
roots = list(order)
for node in order:
    order.extend(children[node])
slots = {}
for node in order[::-1]:
    slots[node] = max(1, sum(slots[c] for c in children[node]))

start = {}
cursor = 0
for node in roots:
    start[node] = cursor
    cursor += slots[node]
for node in order:
    cursor = start[node]
    for child in children[node]:
        start[child] = cursor
        cursor += slots[child]

nodes = df.copy()
nodes["pos_x"] = nodes[NODE_ID].map(lambda n: start[n] + slots[n] / 2)
nodes["pos_y"] = -nodes[LEVEL]
x_of = dict(zip(nodes[NODE_ID], nodes["pos_x"], strict=True))
y_of = dict(zip(nodes[NODE_ID], nodes["pos_y"], strict=True))

# Edges: elbow connectors, four points per parent-child pair (down, across, down), grouped by the child id
links = df[df[PARENT].isin(df[NODE_ID])]
parent_x, parent_y = links[PARENT].map(x_of), links[PARENT].map(y_of)
child_x, child_y = links[NODE_ID].map(x_of), links[NODE_ID].map(y_of)
bus_y = (parent_y + child_y) / 2
corners = [(parent_x, parent_y), (parent_x, bus_y), (child_x, bus_y), (child_x, child_y)]
edges = pd.concat(
    [
        pd.DataFrame({"pos_x": x.to_numpy(), "pos_y": y.to_numpy(), "edge": links[NODE_ID].to_numpy(), "step": step})
        for step, (x, y) in enumerate(corners)
    ]
)

x_enc = alt.X("pos_x:Q", axis=None, scale=alt.Scale(domain=[-0.5, cursor + 0.5], nice=False))
y_enc = alt.Y("pos_y:Q", axis=None, scale=alt.Scale(domain=[-df[LEVEL].max() - 0.45, 0.55], nice=False))

edge_layer = (
    alt.Chart(edges)
    .mark_line(strokeWidth=1.2, opacity=0.5, color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, detail="edge:N", order="step:Q")
)

node_layer = (
    alt.Chart(nodes)
    .mark_circle(size=330, stroke=INK, strokeWidth=1.2, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            TIER.translate(ESCAPE),
            type="nominal",
            title=TIER,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(symbolSize=200, labelFontSize=11, titleFontSize=12),
        ),
        tooltip=[alt.Tooltip(LABEL.translate(ESCAPE), title=LABEL), alt.Tooltip(TIER.translate(ESCAPE), title=TIER)],
    )
)

label_layer = (
    alt.Chart(nodes)
    .mark_text(align="left", dx=6, dy=20, fontSize=10, fontWeight="bold", color=INK)
    .encode(x=x_enc, y=y_enc, text=alt.Text(LABEL.translate(ESCAPE), type="nominal"))
)

chart = (
    alt.layer(edge_layer, node_layer, label_layer)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "network-hierarchical · python · altair · anyplot.ai",
            fontSize=16,
            color=INK,
            anchor="middle",
            subtitle=f"Organizational chart: {len(df)} employees across {df[LEVEL].nunique()} management levels",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save as PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the canonical landscape canvas
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
