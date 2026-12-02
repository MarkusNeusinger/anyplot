"""anyplot.ai
network-basic: Basic Network Graph
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your tables' column names (nodes table: id, name, community; edge table: two ends)
NODE_ID = "id"  # role: extra
NAME = "Person"  # role: extra
COMMUNITY = "Community"  # role: extra
SOURCE = "source"  # role: extra
TARGET = "target"  # role: extra

# Data: replace this block with your own tables, for example
# nodes = pd.read_csv("people.csv") and df = pd.read_csv("friendships.csv") (one row per edge)
np.random.seed(42)
names = ["Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack"]
names += ["Kate", "Leo", "Mia", "Noah", "Olivia", "Paul", "Quinn", "Ryan", "Sara", "Tom"]
nodes = pd.DataFrame(
    {NODE_ID: range(len(names)), NAME: names, COMMUNITY: [f"Group {'ABCD'[i // 5]}" for i in range(len(names))]}
)
# Friendships: four dense groups of five plus bridge edges between neighbouring groups
within = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4)]
ring = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 4)]
bridges = [(0, 5), (4, 10), (9, 15), (14, 19), (2, 6), (8, 11), (13, 16)]
edge_pairs = [(5 * g + a, 5 * g + b) for g in range(4) for a, b in (within if g == 0 else ring)] + bridges
df = pd.DataFrame(edge_pairs, columns=[SOURCE, TARGET])

# Plot: reads only df, nodes and the constants above
n = len(nodes)
src = df[SOURCE].to_numpy()
tgt = df[TARGET].to_numpy()

# Spring layout (Fruchterman-Reingold style): repulsion between all pairs, attraction along edges
positions = np.random.rand(n, 2) * 2 - 1
k = 0.4  # optimal distance parameter
for iteration in range(150):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force
    for s, t in zip(src, tgt, strict=True):
        diff = positions[s] - positions[t]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist)
        displacement[s] -= force
        displacement[t] += force
    cooling = 1 - iteration / 150
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.1 * cooling)

# Rotate so the principal axis lies along the wide canvas dimension, then scale into the unit square
centered = positions - positions.mean(axis=0)
eigvals, eigvecs = np.linalg.eigh(np.cov(centered.T))
principal = eigvecs[:, np.argmax(eigvals)]
angle = np.arctan2(principal[1], principal[0])
rotation = np.array([[np.cos(-angle), -np.sin(-angle)], [np.sin(-angle), np.cos(-angle)]])
positions = centered @ rotation.T
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.8 + 0.1

# Degree from the edge list
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)

# Label layout in pixel space (the view is wider than tall): start below each node, then push
# apart labels that collide with other labels and with node markers, with a pull back to the base
# offset and a cap on the drift so every label stays next to its own node
VIEW_W, VIEW_H, DOMAIN_SPAN = 700, 340, 1.1
px_scale = np.array([VIEW_W / DOMAIN_SPAN, VIEW_H / DOMAIN_SPAN])
node_px = positions * px_scale
node_radius_px = 4.0 + 1.6 * degree  # approximate marker radius in view pixels
base_px_offset = np.tile(np.array([0.0, -20.0]), (n, 1))
label_px_offset = base_px_offset.copy()
min_label_dist_px = 52.0
max_drift_px = 34.0
for _ in range(60):
    label_px = node_px + label_px_offset
    disp = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = label_px[i] - label_px[j]
            dist = max(np.linalg.norm(diff), 0.5)
            if dist < min_label_dist_px:
                push = (min_label_dist_px - dist) * 0.5 * (diff / dist)
                disp[i] += push
                disp[j] -= push
        # keep labels clear of every node marker (own node included)
        gap = label_px[i] - node_px
        gap_dist = np.maximum(np.linalg.norm(gap, axis=1), 0.5)
        clearance = node_radius_px + 10.0
        close = gap_dist < clearance
        if close.any():
            disp[i] += ((clearance[close] - gap_dist[close])[:, None] * gap[close] / gap_dist[close, None]).sum(axis=0)
    label_px_offset += disp
    label_px_offset += (base_px_offset - label_px_offset) * 0.05
    drift_norm = np.linalg.norm(label_px_offset, axis=1, keepdims=True)
    too_far = drift_norm[:, 0] > max_drift_px
    if too_far.any():
        label_px_offset[too_far] = label_px_offset[too_far] / drift_norm[too_far] * max_drift_px
label_pos = positions + label_px_offset / px_scale

nodes = nodes.assign(x=positions[:, 0], y=positions[:, 1], label_x=label_pos[:, 0], label_y=label_pos[:, 1])
nodes = nodes.assign(degree=degree)

# One row per edge end, drawn as a two-point line per edge
edge_lines = pd.concat(
    [
        pd.DataFrame({"edge": np.arange(len(df)), "x": positions[src, 0], "y": positions[src, 1], "end": 0}),
        pd.DataFrame({"edge": np.arange(len(df)), "x": positions[tgt, 0], "y": positions[tgt, 1], "end": 1}),
    ]
)

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
NAME_F = NAME.translate(ESCAPE)
COMMUNITY_F = COMMUNITY.translate(ESCAPE)
span = (-0.05, 1.05)  # unit-square layout with a margin; positions are layout output, not data
x_enc = alt.X("x", type="quantitative", scale=alt.Scale(domain=span), axis=None)
y_enc = alt.Y("y", type="quantitative", scale=alt.Scale(domain=span), axis=None)

# Edges: thin, muted lines (structure, not data categories)
edges_chart = (
    alt.Chart(edge_lines)
    .mark_line(strokeWidth=1.5, opacity=0.45, color=INK_MUTED)
    .encode(x=x_enc, y=y_enc, detail=alt.Detail("edge", type="nominal"), order=alt.Order("end", type="ordinal"))
)

# Nodes: size by degree, color by community; a page-colored stroke separates them from edges
groups = nodes[COMMUNITY].drop_duplicates().tolist()
nodes_chart = (
    alt.Chart(nodes)
    .mark_circle(stroke=PAGE_BG, strokeWidth=3, opacity=0.95)
    .encode(
        x=x_enc,
        y=y_enc,
        size=alt.Size(
            "degree",
            type="quantitative",
            scale=alt.Scale(domain=[degree.min(), degree.max()], range=[150, 450]),
            legend=None,
        ),
        color=alt.Color(
            COMMUNITY_F,
            type="nominal",
            title="Communities",
            sort=None,
            scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE[: len(groups)]),
            legend=alt.Legend(symbolSize=300),
        ),
        tooltip=[
            alt.Tooltip(NAME_F, type="nominal", title=NAME),
            alt.Tooltip(COMMUNITY_F, type="nominal", title=COMMUNITY),
            alt.Tooltip("degree", type="quantitative", title="Connections"),
        ],
    )
)

# Labels carry the anti-collision offset computed above
labels_chart = (
    alt.Chart(nodes)
    .mark_text(fontSize=16, fontWeight="bold", color=INK)
    .encode(
        x=alt.X("label_x", type="quantitative", scale=alt.Scale(domain=span)),
        y=alt.Y("label_y", type="quantitative", scale=alt.Scale(domain=span)),
        text=alt.Text(NAME_F, type="nominal"),
    )
)

chart = (
    alt.layer(edges_chart, nodes_chart, labels_chart)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("network-basic · python · altair · anyplot.ai", fontSize=16),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
