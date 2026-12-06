""" anyplot.ai
network-basic: Basic Network Graph
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import matplotlib.patheffects as path_effects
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
node_index = {name: i for i, name in enumerate(node_names)}
edge_index = np.array([(node_index[src], node_index[tgt]) for src, tgt in edges])
n_nodes = len(node_names)

# Force-directed spring layout (Fruchterman-Reingold, no networkx) over every edge, so
# friends sit close together whatever their department; a weak pull to the centre keeps
# loosely connected parts of the network on the canvas
K = 1 / np.sqrt(n_nodes)
N_ITER = 300
np.random.seed(30)  # fixed seed so the layout is the same on every run
xy = np.random.rand(n_nodes, 2)
for iteration in range(N_ITER):
    diff = xy[:, None, :] - xy[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = (diff * (K**2 / dist**2)[:, :, None]).sum(axis=1)
    delta = xy[edge_index[:, 0]] - xy[edge_index[:, 1]]
    pull = delta * np.linalg.norm(delta, axis=1, keepdims=True) / K
    np.add.at(displacement, edge_index[:, 0], -pull)
    np.add.at(displacement, edge_index[:, 1], pull)
    displacement -= 0.5 * (xy - xy.mean(axis=0))
    step = 0.1 * (1 - iteration / N_ITER) + 0.002
    norm = np.maximum(np.linalg.norm(displacement, axis=1, keepdims=True), 1e-9)
    xy += displacement / norm * np.minimum(norm, step)

span = np.maximum(xy.max(axis=0) - xy.min(axis=0), 1e-9)
xy = (xy - xy.min(axis=0)) / span * 0.88 + 0.06
pos = dict(zip(node_names, xy, strict=True))

# Node size encodes degree (number of connections)
degree = np.bincount(edge_index.ravel(), minlength=n_nodes)
deg_min, deg_max = degree.min(), degree.max()
SIZE_RANGE = [380, 820]
node_sizes = np.interp(degree, [deg_min, deg_max], SIZE_RANGE)
node_colors = [IMPRINT_PALETTE[groups.index(node_group[name]) % len(IMPRINT_PALETTE)] for name in node_names]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.72, bottom=0.03)
ax.set_facecolor(PAGE_BG)

# Edges: one neutral style for every connection, thinner and lighter than the nodes
for src, tgt in edges:
    ax.add_patch(
        FancyArrowPatch(
            tuple(pos[src]),
            tuple(pos[tgt]),
            connectionstyle="arc3,rad=0.12",
            arrowstyle="-",
            color=INK_SOFT,
            linewidth=1.3,
            alpha=0.55,
            zorder=1,
        )
    )

# Nodes: one vectorised scatter, opaque so edges end cleanly at the node rim
ax.scatter(xy[:, 0], xy[:, 1], s=node_sizes, c=node_colors, edgecolors=PAGE_BG, linewidths=1.8, zorder=2)

# Style: the limits are set before the labels, which measure their boxes against the drawn edges
title = "Social Network · network-basic · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=14, fontweight="medium", color=INK, y=0.965)
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.04, 1.04)
ax.axis("off")

# Legends side by side in the reserved top margin: department colors, node size by connections
group_handles = [
    ax.scatter([], [], c=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], s=200, edgecolors=PAGE_BG, label=group)
    for i, group in enumerate(groups)
]
size_handles = [
    ax.scatter([], [], c=INK_SOFT, s=np.interp(d, [deg_min, deg_max], SIZE_RANGE), edgecolors=PAGE_BG, label=str(d))
    for d in sorted({deg_min, (deg_min + deg_max) // 2, deg_max})
]
legend_style = {"fontsize": 9, "title_fontsize": 10, "frameon": True, "borderpad": 0.6}
legends = [
    fig.legend(
        handles=group_handles,
        loc="upper left",
        bbox_to_anchor=(0.03, 0.9),
        ncol=len(groups),
        title=PERSON_DEPT,
        columnspacing=1.2,
        **legend_style,
    ),
    fig.legend(
        handles=size_handles,
        loc="upper right",
        bbox_to_anchor=(0.97, 0.9),
        ncol=len(size_handles),
        title="Connections (node size)",
        columnspacing=1.2,
        # Each circle is centred on its number, with room between the largest one and the title
        scatteryoffsets=[0.15],
        labelspacing=0.9,
        handleheight=4,
        handlelength=2.4,
        **legend_style,
    ),
]
for leg in legends:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)
    leg.get_title().set_color(INK)

# Labels beside each node, with a page-colored halo so a passing edge never cuts through the text.
# Each label first takes the side facing away from its nearest neighbours (measured in inches on the
# page, so the wide axes don't skew the direction). When its box, padded by the halo, touches an edge
# as drawn, another node, an earlier label or a legend, the label turns around its node in 20-degree
# steps and keeps the first clear side, or the side with the fewest touches
axes_inches = ax.get_position().size * fig.get_size_inches()
page_xy = xy * axes_inches
away = page_xy[:, None, :] - page_xy[None, :, :]
away_dist = np.maximum(np.linalg.norm(away, axis=2), 1e-6)[:, :, None]
directions = (away / away_dist**3).sum(axis=1)
directions /= np.maximum(np.linalg.norm(directions, axis=1, keepdims=True), 1e-9)
halo = [path_effects.withStroke(linewidth=3, foreground=PAGE_BG)]
renderer = fig.canvas.get_renderer()
halo_px = 1.5 * fig.dpi / 72
edge_paths = [patch.get_transform().transform_path(patch.get_path()) for patch in ax.patches]
node_px = ax.transData.transform(xy)
node_radius_px = np.sqrt(node_sizes) / 2 * fig.dpi / 72
turns = np.radians([0, 20, -20, 40, -40, 60, -60, 80, -80, 100, -100, 120, -120, 140, -140, 160, -160, 180])
rotations = [np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]) for t in turns]
taken = [leg.get_window_extent(renderer) for leg in legends]


def place_label(label, side, offset):
    """Put the label `offset` points from its node toward `side`, aligned away from the node; return its box."""
    label.xyann = tuple(side * offset)
    label.set_ha("left" if side[0] > 0.35 else "right" if side[0] < -0.35 else "center")
    label.set_va("bottom" if side[1] > 0.35 else "top" if side[1] < -0.35 else "center")
    return label.get_window_extent(renderer).padded(halo_px)


for i, (name, (x, y), s, direction) in enumerate(zip(node_names, xy, node_sizes, directions, strict=True)):
    label = ax.annotate(
        name,
        (x, y),
        xytext=(0, 0),
        textcoords="offset points",
        fontsize=8.5,
        fontweight="bold",
        color=INK,
        path_effects=halo,
        zorder=3,
    )
    sides = [rotation @ direction for rotation in rotations]
    touches = []
    for side in sides:
        box = place_label(label, side, np.sqrt(s) / 2 + 2)
        gap = np.hypot(
            np.clip(node_px[:, 0], box.x0, box.x1) - node_px[:, 0],
            np.clip(node_px[:, 1], box.y0, box.y1) - node_px[:, 1],
        )
        touches.append(
            sum(path.intersects_bbox(box, filled=False) for path in edge_paths)
            + np.delete(gap < node_radius_px, i).sum()
            + sum(box.overlaps(other) for other in taken)
            + (not (fig.bbox.contains(box.x0, box.y0) and fig.bbox.contains(box.x1, box.y1)))
        )
        if touches[-1] == 0:
            break
    taken.append(place_label(label, sides[int(np.argmin(touches))], np.sqrt(s) / 2 + 2))

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
