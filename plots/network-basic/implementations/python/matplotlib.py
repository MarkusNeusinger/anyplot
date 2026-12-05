""" anyplot.ai
network-basic: Basic Network Graph
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per department in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRIDGE_COLOR = "#AE3030"  # Imprint palette position 5 (matte red) — cross-department highlight

# Columns: set these to your table's column names
PERSON = "Person"  # role: source
FRIEND = "Friend"  # role: target
PERSON_DEPT = "Department"  # role: source_group
FRIEND_DEPT = "Friend's department"  # role: target_group

# Data: social network of 20 people across 4 company departments, one row per friendship;
# replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
departments = ["Engineering", "Research", "Marketing", "Design"]
nodes = [
    {"id": 0, "label": "Alice", "group": 0},
    {"id": 1, "label": "Bob", "group": 0},
    {"id": 2, "label": "Carol", "group": 0},
    {"id": 3, "label": "David", "group": 0},
    {"id": 4, "label": "Eve", "group": 0},
    {"id": 5, "label": "Frank", "group": 1},
    {"id": 6, "label": "Grace", "group": 1},
    {"id": 7, "label": "Henry", "group": 1},
    {"id": 8, "label": "Ivy", "group": 1},
    {"id": 9, "label": "Jack", "group": 1},
    {"id": 10, "label": "Kate", "group": 2},
    {"id": 11, "label": "Leo", "group": 2},
    {"id": 12, "label": "Mia", "group": 2},
    {"id": 13, "label": "Noah", "group": 2},
    {"id": 14, "label": "Olivia", "group": 2},
    {"id": 15, "label": "Paul", "group": 3},
    {"id": 16, "label": "Quinn", "group": 3},
    {"id": 17, "label": "Ryan", "group": 3},
    {"id": 18, "label": "Sara", "group": 3},
    {"id": 19, "label": "Tom", "group": 3},
]

edges = [
    # Engineering internal
    (0, 1),
    (0, 2),
    (1, 2),
    (1, 3),
    (2, 4),
    (3, 4),
    # Research internal
    (5, 6),
    (5, 7),
    (6, 8),
    (7, 8),
    (7, 9),
    (8, 9),
    # Marketing internal
    (10, 11),
    (10, 12),
    (11, 13),
    (12, 13),
    (12, 14),
    (13, 14),
    # Design internal
    (15, 16),
    (15, 17),
    (16, 18),
    (17, 18),
    (17, 19),
    (18, 19),
    # Cross-department bridges
    (0, 5),
    (4, 10),
    (9, 15),
    (14, 19),
    (2, 6),
    (8, 11),
    (13, 16),
]
df = pd.DataFrame(
    {
        PERSON: [nodes[src]["label"] for src, _ in edges],
        FRIEND: [nodes[tgt]["label"] for _, tgt in edges],
        PERSON_DEPT: [departments[nodes[src]["group"]] for src, _ in edges],
        FRIEND_DEPT: [departments[nodes[tgt]["group"]] for _, tgt in edges],
    }
)

# Plot: reads only df and the constants above
# Nodes in order of first appearance along the edge list; a node's department is the one it has
# as a source, or as a target when it never starts an edge
edges = list(zip(df[PERSON], df[FRIEND], strict=True))
node_names = list(pd.unique(df[[PERSON, FRIEND]].to_numpy().ravel()))
node_group = dict(zip(df[FRIEND], df[FRIEND_DEPT], strict=True))
node_group.update(zip(df[PERSON], df[PERSON_DEPT], strict=True))
groups = list(dict.fromkeys(node_group[name] for name in node_names))
cross_edge_set = {(src, tgt) for src, tgt in edges if node_group[src] != node_group[tgt]}

# Force-directed spring layout (Fruchterman-Reingold style, no networkx),
# run independently within each department. Laying out each community on
# its own — instead of one global simulation — guarantees spatially
# distinct clusters: cross-department bridge edges are drawn afterwards as
# pure visual connectors and never distort the local layouts.
# Department centres sit on a ring, the first upper-left and the rest clockwise
# (four departments fill the four quadrants).
ring_angles = 0.75 * np.pi - np.arange(len(groups)) * 2 * np.pi / len(groups)
quadrant_centers = 0.62 * np.sqrt(2) * np.column_stack([np.cos(ring_angles), np.sin(ring_angles)])
K_LOCAL = 0.45
np.random.seed(42)  # fixed seed so the layout is the same on every run
pos = {}
for group_index, group in enumerate(groups):
    group_nodes = [name for name in node_names if node_group[name] == group]
    local_edges = [(src, tgt) for src, tgt in edges if (src, tgt) not in cross_edge_set and src in group_nodes]
    m = len(group_nodes)
    idx = {node_id: i for i, node_id in enumerate(group_nodes)}
    local_pos = np.random.randn(m, 2) * 0.3

    for iteration in range(150):
        displacement = np.zeros((m, 2))
        for i in range(m):
            for j in range(i + 1, m):
                diff = local_pos[i] - local_pos[j]
                dist = max(np.linalg.norm(diff), 0.01)
                force = (K_LOCAL * K_LOCAL / dist) * (diff / dist)
                displacement[i] += force
                displacement[j] -= force
        for src, tgt in local_edges:
            i, j = idx[src], idx[tgt]
            diff = local_pos[i] - local_pos[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (dist * dist / K_LOCAL) * (diff / dist)
            displacement[i] -= force
            displacement[j] += force
        cooling = 1 - iteration / 150
        for i in range(m):
            disp_norm = np.linalg.norm(displacement[i])
            if disp_norm > 0:
                local_pos[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.08 * cooling)

    local_pos -= local_pos.mean(axis=0)
    # a one-person department has radius 0 and sits at its centre
    radius = max(np.linalg.norm(local_pos, axis=1).max(), 1e-9)
    local_pos = local_pos / radius * 0.44
    for node_id, i in idx.items():
        pos[node_id] = quadrant_centers[group_index] + local_pos[i]

all_pos = np.array([pos[name] for name in node_names])
pos_min = all_pos.min(axis=0)
pos_max = all_pos.max(axis=0)
for name in node_names:
    pos[name] = (pos[name] - pos_min) / (pos_max - pos_min) * 0.82 + 0.09

# Node degrees for size encoding
degrees = dict.fromkeys(node_names, 0)
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.80, bottom=0.03)
ax.set_facecolor(PAGE_BG)

# Draw curved edges using FancyArrowPatch
for src, tgt in edges:
    is_cross = (src, tgt) in cross_edge_set
    patch = FancyArrowPatch(
        tuple(pos[src]),
        tuple(pos[tgt]),
        connectionstyle="arc3,rad=0.18",
        arrowstyle="-",
        color=BRIDGE_COLOR if is_cross else INK_SOFT,
        linewidth=2.5 if is_cross else 1.6,
        alpha=0.80 if is_cross else 0.45,
        zorder=1,
    )
    ax.add_patch(patch)

# Draw nodes (size encodes degree; large enough to fully contain the label below)
for name in node_names:
    x, y = pos[name]
    size = 1000 + degrees[name] * 200
    color = IMPRINT_PALETTE[groups.index(node_group[name]) % len(IMPRINT_PALETTE)]
    ax.scatter(x, y, s=size, c=color, edgecolors=PAGE_BG, linewidths=2.5, alpha=0.93, zorder=2)

# Draw labels inside nodes — fontsize kept small enough that even the
# longest sample name (six letters) stays within the smallest-degree node's circle
for name in node_names:
    x, y = pos[name]
    ax.text(x, y, name, fontsize=9, fontweight="bold", ha="center", va="center", color=INK, zorder=3)

# Style
title = "Social Network · network-basic · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=14, fontweight="medium", color=INK, y=0.965)
ax.set_xlim(-0.05, 1.05)
ax.set_ylim(-0.05, 1.05)
ax.axis("off")

# Legend — placed as a horizontal row in the reserved top margin, clear of
# the network area, so it never overlaps a department cluster
legend_handles = [
    ax.scatter(
        [], [], c=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], s=350, edgecolors=PAGE_BG, linewidths=2, label=group
    )
    for i, group in enumerate(groups)
]
leg = fig.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.885),
    ncol=len(groups),
    fontsize=10,
    title="Departments",
    title_fontsize=11,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_alpha(0.92)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
