""" anyplot.ai
network-basic: Basic Network Graph
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_curve,
    geom_point,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
EDGE_COLOR = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette: all eight positions, one per department in order (first always #009E73)
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source department"  # role: source_group
TARGET_GROUP = "Target department"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
# A small social network with 20 people in 4 departments, one row per friendship
np.random.seed(42)
departments = {
    "Research": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Marketing": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Engineering": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "Design": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
department_of = {person: department for department, people in departments.items() for person in people}
friendships = [
    # Research internal connections
    ("Alice", "Bob"),
    ("Alice", "Carol"),
    ("Bob", "Carol"),
    ("Bob", "David"),
    ("Carol", "Eve"),
    ("David", "Eve"),
    # Marketing internal connections
    ("Frank", "Grace"),
    ("Frank", "Henry"),
    ("Grace", "Ivy"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Ivy", "Jack"),
    # Engineering internal connections
    ("Kate", "Leo"),
    ("Kate", "Mia"),
    ("Leo", "Noah"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Noah", "Olivia"),
    # Design internal connections
    ("Paul", "Quinn"),
    ("Paul", "Ryan"),
    ("Quinn", "Sara"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    # Cross-group connections (bridges between communities)
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(friendships, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(department_of)
df[TARGET_GROUP] = df[TARGET].map(department_of)

# Plot: reads only df and the constants above
# Nodes are the distinct people of the edge list in order of first appearance, each with its department
names = pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel())
n = len(names)
index = {name: i for i, name in enumerate(names)}
department_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
}
node_department = [department_by_node[name] for name in names]
department_order = list(pd.unique(pd.Series(node_department)))
node_group = [department_order.index(department) for department in node_department]
edges = [(index[s], index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]

# Layout: each group anchored to a cell of a grid over the canvas, force-directed within each group
grid_cols = int(np.ceil(np.sqrt(len(department_order))))
grid_rows = int(np.ceil(len(department_order) / grid_cols))
anchor_x = np.linspace(0.18, 0.84, grid_cols) if grid_cols > 1 else np.array([0.51])
anchor_y = np.linspace(0.77, 0.23, grid_rows) if grid_rows > 1 else np.array([0.5])
group_corners = {g: np.array([anchor_x[g % grid_cols], anchor_y[g // grid_cols]]) for g in range(len(department_order))}

# Place each group's nodes in a circle around their anchor
group_node_map = {g: [i for i in range(n) if node_group[i] == g] for g in range(len(department_order))}
positions = np.zeros((n, 2))
for group_id, node_indices in group_node_map.items():
    m = len(node_indices)
    center = group_corners[group_id]
    for idx, ni in enumerate(node_indices):
        angle = (idx / m) * 2 * np.pi
        positions[ni] = center + 0.14 * np.array([np.cos(angle), np.sin(angle)])

# Intra-group spring layout with centroid anchor (200 iterations)
k = 0.13
for iteration in range(200):
    displacement = np.zeros((n, 2))

    # Repulsion between same-group nodes only
    for i in range(n):
        for j in range(i + 1, n):
            if node_group[i] != node_group[j]:
                continue
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.001)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force

    # Attraction along intra-group edges only
    for src, tgt in edges:
        if node_group[src] != node_group[tgt]:
            continue
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.001)
        force = (dist * dist / k) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force

    # Strong centroid anchor keeps each group in its grid cell
    for i in range(n):
        center = group_corners[node_group[i]]
        displacement[i] += 0.35 * (center - positions[i])

    cooling = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.025 * cooling)

# The panel maps more pixels per data-unit horizontally than vertically (16:9
# canvas minus the right-hand legend column), so an isotropic spring layout
# renders each quadrant's circular cluster as a squashed ellipse. Stretch the
# vertical spread around each group's centroid to compensate, without shrinking
# the horizontal footprint that already fills the canvas width.
Y_ASPECT_COMPENSATION = 1.45
for i in range(n):
    center = group_corners[node_group[i]]
    positions[i][1] = center[1] + (positions[i][1] - center[1]) * Y_ASPECT_COMPENSATION

# Calculate node degrees for sizing and tooltips
degrees = np.zeros(n, dtype=int)
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Plot frames: derived columns are named once here
X, Y, X_END, Y_END = "x", "y", "xend", "yend"
LABEL, DEPARTMENT, NODE_SIZE, CONNECTIONS = "label", "Department", "size", "Connections"
LABEL_X, LABEL_Y = "label_x", "label_y"

df_edges = pd.DataFrame(
    {
        X: [positions[s][0] for s, _ in edges],
        Y: [positions[s][1] for s, _ in edges],
        X_END: [positions[t][0] for _, t in edges],
        Y_END: [positions[t][1] for _, t in edges],
    }
)
df_nodes = pd.DataFrame(
    {
        X: positions[:, 0],
        Y: positions[:, 1],
        LABEL: names,
        DEPARTMENT: node_department,
        # Wider spread than a flat linear term so hub nodes (higher degree)
        # stand out as a clear focal point rather than a subtle size nudge.
        NODE_SIZE: 6 + degrees * 1.8,
        CONNECTIONS: degrees,
    }
)


# Label placement: above, below, left or right of each node, whichever side keeps
# the label centre farthest from every edge (straight-line approximation).
def seg_dist(p, a, b):
    ab, ap = b - a, p - a
    t = np.clip(np.dot(ap, ab) / max(np.dot(ab, ab), 1e-9), 0, 1)
    return np.linalg.norm(p - (a + t * ab))


label_x, label_y = [], []
for node in range(n):
    x, y = positions[node]
    label_len = len(str(names[node]))
    half_w = 0.011 * label_len + 0.03
    best, best_score = None, -1.0
    for dx, dy in [(0, 0.095), (0, -0.095), (-half_w, 0), (half_w, 0)]:
        p = np.array([x + dx, y + dy])
        # sample along the label's width so a passing edge is detected anywhere on it
        probes = [p + np.array([s * 0.011 * label_len / 2, 0]) for s in (-1, 0, 1)]
        score = min(seg_dist(q, np.array(positions[s]), np.array(positions[t])) for q in probes for s, t in edges)
        # also keep clear of other nodes and of labels already placed
        others = [np.array(positions[o]) for o in range(n) if o != node]
        others += [np.array([lx, ly]) for lx, ly in zip(label_x, label_y, strict=True)]
        score = min(score, min(np.linalg.norm(q - o) * 0.6 for q in probes for o in others))
        # keep labels inside the panel
        if not (-0.03 < p[0] < 1.03 and -0.1 < p[1] < 1.08):
            continue
        if score > best_score:
            best, best_score = (p[0], p[1]), score
    if best is None:  # no side fits inside the panel: the label goes above the node, clipped to the panel
        best = (np.clip(x, -0.03, 1.03), np.clip(y + 0.095, -0.1, 1.08))
    label_x.append(best[0])
    label_y.append(best[1])
df_nodes[LABEL_X] = label_x
df_nodes[LABEL_Y] = label_y

# Plot — no coord_fixed so the network fills the full 16:9 landscape canvas
plot = (
    ggplot()
    + geom_curve(
        aes(x=X, y=Y, xend=X_END, yend=Y_END), data=df_edges, color=EDGE_COLOR, size=1.5, alpha=0.6, curvature=0.15
    )
    + geom_point(
        aes(x=X, y=Y, color=DEPARTMENT, size=NODE_SIZE),
        data=df_nodes,
        tooltips=layer_tooltips()
        .line(f"@{LABEL}")
        .line(f"{DEPARTMENT}|@{DEPARTMENT}")
        .line(f"{CONNECTIONS}|@{CONNECTIONS}"),
        stroke=1.5,
        alpha=0.95,
    )
    + geom_text(aes(x=LABEL_X, y=LABEL_Y, label=LABEL), data=df_nodes, size=6, color=INK_SOFT, fontface="bold")
    + scale_color_manual(values=IMPRINT, name=DEPARTMENT)
    + scale_size_identity()
    + scale_x_continuous(limits=(-0.05, 1.05))
    + scale_y_continuous(limits=(-0.12, 1.1))
    + labs(title="Office Social Network · network-basic · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        panel_border=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=14, face="bold", color=INK),
        legend_position="right",
        legend_key_size=14,
        legend_spacing=4,
        legend_box_spacing=6,
        legend_margin=6,
        plot_margin=[15, 8, 10, 10],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
