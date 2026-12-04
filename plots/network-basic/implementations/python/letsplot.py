"""anyplot.ai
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

# Imprint palette (first series always #009E73), one position per group in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CURVATURE = 0.15  # edge bow passed to geom_curve and used to keep labels off the drawn arc

# Columns: set these to your edge list's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source department"  # role: source_group
TARGET_GROUP = "Target department"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
RESEARCH = ["Alice", "Bob", "Carol", "David", "Eve"]
MARKETING = ["Frank", "Grace", "Henry", "Ivy", "Jack"]
ENGINEERING = ["Kate", "Leo", "Mia", "Noah", "Olivia"]
DESIGN = ["Paul", "Quinn", "Ryan", "Sara", "Tom"]
friendships = [
    # Within Research
    ("Alice", "Bob"),
    ("Alice", "Carol"),
    ("Bob", "Carol"),
    ("Bob", "David"),
    ("Carol", "Eve"),
    ("David", "Eve"),
    # Within Marketing
    ("Frank", "Grace"),
    ("Frank", "Henry"),
    ("Grace", "Ivy"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Ivy", "Jack"),
    # Within Engineering
    ("Kate", "Leo"),
    ("Kate", "Mia"),
    ("Leo", "Noah"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Noah", "Olivia"),
    # Within Design
    ("Paul", "Quinn"),
    ("Paul", "Ryan"),
    ("Quinn", "Sara"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    # Bridges between departments
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
department = {
    **dict.fromkeys(RESEARCH, "Research"),
    **dict.fromkeys(MARKETING, "Marketing"),
    **dict.fromkeys(ENGINEERING, "Engineering"),
    **dict.fromkeys(DESIGN, "Design"),
}
df = pd.DataFrame(friendships, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(department)
df[TARGET_GROUP] = df[TARGET].map(department)

# Plot: reads only df and the constants above
# Nodes are the distinct names in the edge list, with their group and degree
node_names = list(pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel()))
node_group = dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)) | dict(zip(df[TARGET], df[TARGET_GROUP], strict=True))
groups = list(dict.fromkeys(node_group[name] for name in node_names))
group_index = {g: i for i, g in enumerate(groups)}
n = len(node_names)
node_index = {name: i for i, name in enumerate(node_names)}
edge_pairs = [(node_index[s], node_index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
node_group_id = np.array([group_index[node_group[name]] for name in node_names])
degree = np.bincount(np.array(edge_pairs).ravel(), minlength=n)

# Layout: each group is anchored to a cell of a two-column grid, force-directed within the group
n_rows = int(np.ceil(len(groups) / 2))
group_centers = np.array(
    [
        [0.18 if g % 2 == 0 else 0.84, np.linspace(0.77, 0.23, n_rows)[g // 2] if n_rows > 1 else 0.5]
        for g in range(len(groups))
    ]
)

positions = np.zeros((n, 2))
for g in range(len(groups)):
    members = np.flatnonzero(node_group_id == g)
    for idx, ni in enumerate(members):
        angle = (idx / len(members)) * 2 * np.pi
        positions[ni] = group_centers[g] + 0.14 * np.array([np.cos(angle), np.sin(angle)])

# Intra-group spring layout with centroid anchor (200 iterations)
k = 0.13
for iteration in range(200):
    displacement = np.zeros((n, 2))

    # Repulsion between same-group nodes only
    for i in range(n):
        for j in range(i + 1, n):
            if node_group_id[i] != node_group_id[j]:
                continue
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.001)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force

    # Attraction along intra-group edges only
    for src, tgt in edge_pairs:
        if node_group_id[src] != node_group_id[tgt]:
            continue
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.001)
        force = (dist * dist / k) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force

    # Strong centroid anchor keeps each group in its cell
    displacement += 0.35 * (group_centers[node_group_id] - positions)

    cooling = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.025 * cooling)

# The panel maps more pixels per data-unit horizontally than vertically (16:9
# canvas minus the right-hand legend column), so an isotropic spring layout
# renders each cluster as a squashed ellipse. Stretch the vertical spread around
# each group's center to compensate.
Y_ASPECT_COMPENSATION = 1.45
positions[:, 1] = (
    group_centers[node_group_id, 1] + (positions[:, 1] - group_centers[node_group_id, 1]) * Y_ASPECT_COMPENSATION
)


# Label placement: above, below, left or right of each node, whichever side keeps
# the label centre farthest from every drawn edge arc and from nodes and labels.
def arc_points(a, b, samples=12):
    """Points along the bowed arc geom_curve draws between a and b."""
    t = np.linspace(0, 1, samples)[:, None]
    chord = b - a
    bow = CURVATURE * 1.0 * np.array([-chord[1], chord[0]])
    return a + t * chord + 4 * t * (1 - t) * bow


edge_arcs = np.vstack([arc_points(positions[s], positions[t]) for s, t in edge_pairs])
label_pos = []
for i, name in enumerate(node_names):
    x, y = positions[i]
    half_w = 0.011 * len(str(name)) + 0.03
    best, best_score = np.array([x, y + 0.095]), -1.0
    for dx, dy in [(0, 0.095), (0, -0.095), (-half_w, 0), (half_w, 0)]:
        p = np.array([x + dx, y + dy])
        if not (-0.03 < p[0] < 1.03 and -0.1 < p[1] < 1.08):
            continue
        # sample along the label's width so a passing edge is detected anywhere on it
        probes = [p + np.array([s * 0.011 * len(str(name)) / 2, 0]) for s in (-1, 0, 1)]
        score = min(np.linalg.norm(edge_arcs - q, axis=1).min() for q in probes)
        # also keep clear of other nodes and of labels already placed
        others = np.vstack([np.delete(positions, i, axis=0), np.array(label_pos).reshape(-1, 2)])
        score = min(score, min(np.linalg.norm(others - q, axis=1).min() * 0.6 for q in probes))
        if score > best_score:
            best, best_score = p, score
    label_pos.append(best)
label_pos = np.array(label_pos)

# Frames the layers read: one row per edge and one row per node
X, Y, XEND, YEND = "x", "y", "xend", "yend"
NAME, GROUP, SIZE, DEGREE, LABEL_X, LABEL_Y = "name", "department", "size", "degree", "label_x", "label_y"
edges_xy = pd.DataFrame(
    {
        X: [positions[s, 0] for s, _ in edge_pairs],
        Y: [positions[s, 1] for s, _ in edge_pairs],
        XEND: [positions[t, 0] for _, t in edge_pairs],
        YEND: [positions[t, 1] for _, t in edge_pairs],
    }
)
nodes_xy = pd.DataFrame(
    {
        NAME: node_names,
        GROUP: [node_group[name] for name in node_names],
        X: positions[:, 0],
        Y: positions[:, 1],
        # Hub nodes (higher degree) stand out as focal points
        SIZE: 6 + degree * 1.8,
        DEGREE: degree,
        LABEL_X: label_pos[:, 0],
        LABEL_Y: label_pos[:, 1],
    }
)

plot = (
    ggplot()
    + geom_curve(
        aes(x=X, y=Y, xend=XEND, yend=YEND), data=edges_xy, color=EDGE_COLOR, size=1.5, alpha=0.6, curvature=CURVATURE
    )
    + geom_point(
        aes(x=X, y=Y, color=GROUP, size=SIZE),
        data=nodes_xy,
        tooltips=layer_tooltips().line(f"@{NAME}").line(f"Department|@{GROUP}").line(f"Connections|@{DEGREE}"),
        stroke=1.5,
        alpha=0.95,
    )
    + geom_text(aes(x=LABEL_X, y=LABEL_Y, label=NAME), data=nodes_xy, size=6, color=INK_SOFT, fontface="bold")
    + scale_color_manual(values=IMPRINT[: len(groups)], breaks=groups, name="Department")
    + scale_size_identity()
    + scale_x_continuous(limits=(-0.05, 1.05))
    + scale_y_continuous(limits=(-0.12, 1.1))
    + labs(
        title="Office Social Network · network-basic · python · letsplot · anyplot.ai",
        caption="Node size = number of connections",
    )
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_caption=element_text(size=12, color=INK_SOFT),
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
