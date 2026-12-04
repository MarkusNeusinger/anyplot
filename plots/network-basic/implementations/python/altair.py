""" anyplot.ai
network-basic: Basic Network Graph
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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

# Columns: set these to your table's column names (one row per friendship)
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group
NAME = "Person"  # role: extra
COMMUNITY = "Circle"  # role: extra

# Data: replace this block with your own table, for example
# df = pd.read_csv("friendships.csv") (one row per edge, with the group of both ends)
np.random.seed(13)
names = ["Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack"]
names += ["Kate", "Leo", "Mia", "Noah", "Olivia", "Paul", "Quinn", "Ryan", "Sara", "Tom"]
circles = ["Book club", "Climbing gym", "Choir", "Office"]
# Friendships: four dense groups of five plus bridge edges between neighbouring groups
within = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4)]
ring = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 4)]
bridges = [(0, 5), (4, 10), (9, 15), (14, 19), (2, 6), (8, 11), (13, 16)]
edge_pairs = [(5 * g + a, 5 * g + b) for g in range(4) for a, b in (within if g == 0 else ring)] + bridges
df = pd.DataFrame(
    {
        SOURCE: [names[a] for a, b in edge_pairs],
        TARGET: [names[b] for a, b in edge_pairs],
        SOURCE_GROUP: [circles[a // 5] for a, b in edge_pairs],
        TARGET_GROUP: [circles[b // 5] for a, b in edge_pairs],
    }
)

# Plot: reads only df and the constants above; the nodes are the distinct ends of the edges
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis([NAME, COMMUNITY], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis([NAME, COMMUNITY], axis=1),
    ]
)
nodes = ends.drop_duplicates(NAME).sort_values(NAME).reset_index(drop=True)
n = len(nodes)
node_index = {name: i for i, name in enumerate(nodes[NAME])}
src = df[SOURCE].map(node_index).to_numpy()
tgt = df[TARGET].map(node_index).to_numpy()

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
label_half_w = 4.6 * nodes[NAME].str.len().to_numpy() + 4.0  # half width of a 16 pt bold label in view px
label_half_h = 11.0
# Sample points along every edge, so a label box can be tested against the edge lines
t_samples = np.linspace(0, 1, 25)[None, :, None]
edge_samples = (node_px[src][:, None, :] * (1 - t_samples) + node_px[tgt][:, None, :] * t_samples).reshape(-1, 2)
# Candidate spots: eight directions around the node, each hugging the marker
directions = np.array([[0, -1], [0, 1], [1, 0], [-1, 0], [1, -1], [-1, -1], [1, 1], [-1, 1]], dtype=float)


def box_hits(center, half_w, pts):
    return int(((np.abs(pts[:, 0] - center[0]) < half_w) & (np.abs(pts[:, 1] - center[1]) < label_half_h)).sum())


label_px = np.zeros((n, 2))
chosen = np.full(n, -1)
for _sweep in range(3):
    for i in range(n):
        best_cost, best_center, best_k = np.inf, None, -1
        for k, d in enumerate(directions):
            reach = node_radius_px[i] + 5.0
            center = node_px[i] + d * np.array([reach + label_half_w[i], reach + label_half_h])
            cost = 3.0 * box_hits(center, label_half_w[i] + 2, edge_samples)
            cost += 40.0 * box_hits(center, label_half_w[i] + 2, node_px[np.arange(n) != i])
            for j in np.flatnonzero(chosen >= 0):
                if j != i and (
                    abs(center[0] - label_px[j, 0]) < label_half_w[i] + label_half_w[j]
                    and abs(center[1] - label_px[j, 1]) < 2 * label_half_h
                ):
                    cost += 60.0
            cost += 0.5 * k  # prefer below, above, right, left
            if cost < best_cost:
                best_cost, best_center, best_k = cost, center, k
        label_px[i], chosen[i] = best_center, best_k
label_pos = label_px / px_scale
label_px_offset = label_px - node_px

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
            title="Connections",
            legend=alt.Legend(
                format="d", symbolFillColor=INK_MUTED, symbolStrokeColor=PAGE_BG, values=sorted(set(degree.tolist()))
            ),
        ),
        color=alt.Color(
            COMMUNITY_F,
            type="nominal",
            title=COMMUNITY,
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
        labelFontSize=11,
        titleFontSize=11,
        padding=8,
        titlePadding=8,
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
