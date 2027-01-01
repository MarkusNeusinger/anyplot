""" anyplot.ai
network-basic: Basic Network Graph
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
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
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_size,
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

# Constants
CURVATURE = 0.15  # bend of the drawn edges, shared by geom_curve and the label placement


def nearest_on_segments(points, a, b):
    """Nearest point on each segment a[j]-b[j] to each point, shape (points, segments, 2)."""
    ab = b - a
    t = np.einsum("pjk,jk->pj", points[:, None, :] - a[None], ab) / np.maximum((ab * ab).sum(axis=1), 1e-9)
    return a[None] + np.clip(t, 0, 1)[:, :, None] * ab[None]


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
edges = [(index[s], index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]

# Layout: Fruchterman-Reingold spring layout over every edge, started on a circle so it is
# deterministic; a short-range push keeps each node off the edges it does not belong to
angles = 2 * np.pi * np.arange(n) / n
positions = np.column_stack([np.cos(angles), np.sin(angles)]) * 0.5
k = 1.0 / np.sqrt(n)
iterations = 400
src_idx = np.array([s for s, _ in edges])
tgt_idx = np.array([t for _, t in edges])
not_endpoint = (np.arange(n)[:, None] != src_idx[None]) & (np.arange(n)[:, None] != tgt_idx[None])
for iteration in range(iterations):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 1e-3)
    displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
    delta = positions[src_idx] - positions[tgt_idx]
    pull = delta * np.linalg.norm(delta, axis=1, keepdims=True) / k
    np.subtract.at(displacement, src_idx, pull)
    np.add.at(displacement, tgt_idx, pull)
    away = positions[:, None, :] - nearest_on_segments(positions, positions[src_idx], positions[tgt_idx])
    gap = np.maximum(np.linalg.norm(away, axis=2), 1e-3)
    push = np.where(not_endpoint & (gap < 0.6 * k), (0.6 * k - gap) * 4 * k / gap, 0.0)
    displacement += (push[:, :, None] * away).sum(axis=1)
    step = 0.1 * (1 - iteration / iterations) + 0.002
    norm = np.maximum(np.linalg.norm(displacement, axis=1), 1e-9)
    positions += displacement / norm[:, None] * np.minimum(norm, step)[:, None]

# Fit the layout to the unit square on both axes so it fills the landscape panel
positions = (positions - positions.min(axis=0)) / np.ptp(positions, axis=0)

# Calculate node degrees for sizing and tooltips
degrees = np.zeros(n, dtype=int)
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Plot frames: derived columns are named once here
X, Y, X_END, Y_END = "x", "y", "xend", "yend"
LABEL, DEPARTMENT, CONNECTIONS = "label", "Department", "Connections"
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
    {X: positions[:, 0], Y: positions[:, 1], LABEL: names, DEPARTMENT: node_department, CONNECTIONS: degrees}
)

# Each edge as the arc geom_curve draws, sampled on both possible bends, so labels keep clear of the curve
arc_t = np.linspace(0, 1, 9)
edge_paths = []
for src, tgt in edges:
    a, b = positions[src], positions[tgt]
    normal = np.array([a[1] - b[1], b[0] - a[0]])
    for side in (-1, 1):
        bulge = side * CURVATURE * 2 * arc_t * (1 - arc_t)
        edge_paths.append(a + arc_t[:, None] * (b - a) + bulge[:, None] * normal)

# Label placement: beside, above, below or diagonal to each node, the nearest side that keeps
# the label clear of every edge, every other node and the labels already placed
# Distances are measured in panel proportions: a data unit on y spans about 0.57 of the pixels one spans on x
to_px = np.array([1.0, 0.57])
arc_starts = np.concatenate([path[:-1] for path in edge_paths]) * to_px
arc_ends = np.concatenate([path[1:] for path in edge_paths]) * to_px
label_x, label_y = [], []
for node in range(n):
    x, y = positions[node]
    label_len = len(str(names[node]))
    grow = 0.012 * (degrees[node] - degrees.min())  # bigger nodes push their label farther out
    half_w = 0.0105 * label_len + 0.022 + grow
    off_y = 0.062 + grow * 1.6
    best, best_score = None, -1.0
    # nearest sides first; the first side that is clear enough wins, so labels stay beside their node
    sides = [(half_w, 0), (-half_w, 0), (0, off_y), (0, -off_y)]
    sides += [(sx * half_w * 0.6, sy * off_y * 0.75) for sx in (1, -1) for sy in (1, -1)]
    for dx, dy in sides:
        p = np.array([x + dx, y + dy])
        # keep labels inside the panel
        if not (-0.10 < p[0] < 1.04 and -0.09 < p[1] < 1.09):
            continue
        # sample across the label's width and height so a passing edge is detected anywhere on it
        probes = np.array(
            [(p + np.array([sx * 0.011 * label_len / 2, sy * 0.02])) * to_px for sx in (-1, 0, 1) for sy in (-1, 1)]
        )
        score = np.linalg.norm(probes[:, None, :] - nearest_on_segments(probes, arc_starts, arc_ends), axis=2).min()
        others = np.vstack([np.delete(positions, node, axis=0), np.column_stack([label_x, label_y]).reshape(-1, 2)])
        clearance = np.linalg.norm(probes[:, None, :] - (others * to_px)[None], axis=2).min() - 0.025
        # a label belongs to its own node: it must stand clearly nearer to it than to any other node
        own = np.linalg.norm((p - positions[node]) * to_px)
        nearest_other = np.linalg.norm((p - np.delete(positions, node, axis=0)) * to_px, axis=1).min()
        score = min(score, clearance, 0.03, (nearest_other - own) * 0.5)
        if score > best_score + 1e-6:
            best, best_score = (p[0], p[1]), score
    if best is None:  # no side fits inside the panel: the label goes above the node, clipped to the panel
        best = (np.clip(x, -0.10, 1.04), np.clip(y + 0.075, -0.09, 1.09))
    label_x.append(best[0])
    label_y.append(best[1])
# The node on the right edge of the layout has no room for a centred label beside it, and every side
# above or below it meets an arc: its label starts just right of the node, level with its center
HJUST = "hjust"
edge_node = int(np.argmax(positions[:, 0]))
label_x[edge_node] = positions[edge_node, 0] + 0.02
label_y[edge_node] = positions[edge_node, 1]
df_nodes[LABEL_X] = label_x
df_nodes[LABEL_Y] = label_y
df_nodes[HJUST] = 0.5
df_nodes.loc[edge_node, HJUST] = 0.0

# Plot — no coord_fixed so the network fills the full 16:9 landscape canvas
plot = (
    ggplot()
    + geom_curve(
        aes(x=X, y=Y, xend=X_END, yend=Y_END),
        data=df_edges,
        color=EDGE_COLOR,
        size=1.2,
        alpha=0.55,
        curvature=-CURVATURE,
    )
    + geom_point(
        aes(x=X, y=Y, color=DEPARTMENT, size=CONNECTIONS),
        data=df_nodes,
        tooltips=layer_tooltips()
        .line(f"@{LABEL}")
        .line(f"{DEPARTMENT}|@{DEPARTMENT}")
        .line(f"{CONNECTIONS}|@{CONNECTIONS}"),
        alpha=0.95,
    )
    + geom_text(
        aes(x=LABEL_X, y=LABEL_Y, label=LABEL, hjust=HJUST), data=df_nodes, size=6, color=INK_SOFT, fontface="bold"
    )
    + scale_color_manual(values=IMPRINT, name=DEPARTMENT)
    + scale_size(range=[5, 13], name=CONNECTIONS, breaks=sorted(set(degrees.tolist())))
    + guides(
        color=guide_legend(override_aes={"size": 7}), size=guide_legend(override_aes={"color": INK_SOFT, "alpha": 0.8})
    )
    + scale_x_continuous(limits=(-0.13, 1.07))
    + scale_y_continuous(limits=(-0.1, 1.1))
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
