""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_segment,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_identity,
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
EDGE_COLOR = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions, one per community in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 186  # the layout's own seed, so any table gets the same layout on every run

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
WEIGHT = "Weight"  # role: weight
SOURCE_TEAM = "Source team"  # role: source_group
TARGET_TEAM = "Target team"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
# 50-node social network with 3 communities; one row per friendship
np.random.seed(42)
people = [
    "Ava", "Ben", "Chloe", "Daniel", "Emma", "Felix", "Grace", "Henry", "Isla", "Jack",
    "Kira", "Liam", "Maya", "Noah", "Olivia", "Paul", "Quinn", "Rosa",
    "Sam", "Tara", "Umar", "Vera", "Will", "Xena", "Yusuf", "Zoe", "Aaron", "Bella",
    "Caleb", "Dana", "Eli", "Fiona", "Gabe", "Hana", "Ivan",
    "Jade", "Kofi", "Lena", "Marco", "Nina", "Oscar", "Priya", "Ravi", "Sofia", "Theo",
    "Uma", "Victor", "Wendy", "Yara", "Zack",
]  # fmt: skip
community_sizes = [18, 17, 15]
community_names = ["Engineering", "Marketing", "Sales"]
team_of = [name for name, size in zip(community_names, community_sizes, strict=True) for _ in range(size)]
bounds = np.cumsum([0, *community_sizes])
rows = []
for start, end in zip(bounds[:-1], bounds[1:], strict=True):
    for i in range(start, end):
        for j in range(i + 1, end):
            if np.random.random() < 0.3:
                rows.append((i, j, np.random.uniform(0.5, 1.0)))
for a, b in [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]:
    rows.append((a, b, np.random.uniform(0.2, 0.5)))
df = pd.DataFrame(
    {
        SOURCE: [people[i] for i, _, _ in rows],
        TARGET: [people[j] for _, j, _ in rows],
        WEIGHT: [w for _, _, w in rows],
        SOURCE_TEAM: [team_of[i] for i, _, _ in rows],
        TARGET_TEAM: [team_of[j] for _, j, _ in rows],
    }
)

# Plot
# Nodes come from the edge list, in order of first appearance
ids = pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel())
n = len(ids)
index = {node: i for i, node in enumerate(ids)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
team_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_TEAM], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_TEAM], strict=True)),
}

# Force-directed layout (Fruchterman-Reingold), vectorised over node pairs and edges; the start positions come
# from a local generator, not from the global one that only the sample's Data block seeds
rng = np.random.default_rng(LAYOUT_SEED)
positions = rng.random((n, 2)) * 2 - 1
k = 0.5
iterations = 200
for iteration in range(iterations):
    # Repulsion between every pair of nodes, k^2 / d along the line between them
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    np.fill_diagonal(dist, np.inf)
    displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
    # Attraction along every edge, d^2 / k
    edge_diff = positions[src] - positions[tgt]
    edge_dist = np.maximum(np.linalg.norm(edge_diff, axis=1), 0.01)
    attractive = (edge_dist / k)[:, None] * edge_diff
    np.add.at(displacement, src, -attractive)
    np.add.at(displacement, tgt, attractive)
    # Each node moves at most the cooling temperature
    temperature = 1 - iteration / iterations
    disp_norm = np.maximum(np.linalg.norm(displacement, axis=1), 1e-12)
    positions += displacement / disp_norm[:, None] * np.minimum(disp_norm, 0.15 * temperature)[:, None]

# Normalize positions to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Plot frames: derived columns are named once here
X, Y, X_END, Y_END = "x", "y", "x_end", "y_end"
EDGE_SIZE, EDGE_ALPHA, NODE_SIZE, CONNECTIONS = "edge_size", "edge_alpha", "node_size", "Connections"
TEAM, NAME = "Team", "Name"

# Edge width and opacity follow weights on a 0 to 1 scale; weights on a larger scale are divided by the largest
weight = df[WEIGHT].to_numpy() / max(1.0, df[WEIGHT].max())
edges = pd.DataFrame(
    {
        X: positions[src, 0],
        Y: positions[src, 1],
        X_END: positions[tgt, 0],
        Y_END: positions[tgt, 1],
        EDGE_SIZE: 0.3 + weight * 0.9,
        EDGE_ALPHA: 0.15 + weight * 0.35,
    }
)
degrees = np.bincount(np.concatenate([src, tgt]), minlength=n)
nodes = pd.DataFrame(
    {
        X: positions[:, 0],
        Y: positions[:, 1],
        NAME: [str(node) for node in ids],
        TEAM: [team_by_node[node] for node in ids],
        CONNECTIONS: degrees,
        NODE_SIZE: 4 + degrees * 0.9,
    }
)
# Hubs: the two best-connected people of each team carry a name label
hubs = nodes.sort_values(CONNECTIONS, ascending=False, kind="stable").groupby(TEAM, sort=False).head(2).copy()
pad = 0.05
x_limits = (nodes[X].min() - pad, nodes[X].max() + pad)
y_limits = (nodes[Y].min() - pad, nodes[Y].max() + pad)
# Each hub label goes to the first side of its node (above, below, right, left, then the diagonals) where its box
# covers no node and no earlier label and stays inside the panel; with no clear side, to the side covering the fewest.
# Sizes in layout units at ggsize(600, 600) on the 0-to-1 layout: a node of point size s has a radius of about
# 0.0022 * s, and a label box is about 0.0225 high and 0.015 plus 0.0105 per letter wide; the node radius and the
# box height below carry a small margin, so a label keeps some air around the discs it passes
LABEL_X, LABEL_Y = "label_x", "label_y"
node_radius = nodes[NODE_SIZE].to_numpy() * 0.0022 + 0.002
box_h, rim_gap = 0.024, 0.003
sides = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]
label_x, label_y, boxes = [], [], []
for _, hub in hubs.iterrows():
    box_w = 0.015 + 0.0105 * len(hub[NAME])
    reach = hub[NODE_SIZE] * 0.0022 + rim_gap
    candidates = []
    for dx, dy in sides:
        corner = reach * (0.7071 if dx and dy else 1)
        cx, cy = hub[X] + dx * (corner + box_w / 2), hub[Y] + dy * (corner + box_h / 2)
        x0, x1, y0, y1 = cx - box_w / 2, cx + box_w / 2, cy - box_h / 2, cy + box_h / 2
        nearest = np.hypot(np.clip(nodes[X], x0, x1) - nodes[X], np.clip(nodes[Y], y0, y1) - nodes[Y])
        covered = (
            (nearest < node_radius).sum()
            + sum(x0 < bx1 and bx0 < x1 and y0 < by1 and by0 < y1 for bx0, bx1, by0, by1 in boxes)
            + (x0 < x_limits[0] or x1 > x_limits[1] or y0 < y_limits[0] or y1 > y_limits[1])
        )
        candidates.append((covered, cx, cy, (x0, x1, y0, y1)))
        if covered == 0:
            break
    _, cx, cy, box = min(candidates, key=lambda candidate: candidate[0])
    label_x.append(cx)
    label_y.append(cy)
    boxes.append(box)
hubs[LABEL_X] = label_x
hubs[LABEL_Y] = label_y
CAPTION = (
    "Node size: number of connections · Edge width and opacity: friendship strength · Labels: top two hubs per team"
)

# Title: len("network-force-directed · python · letsplot · anyplot.ai") = 55 < 67, no scaling
TITLE = "network-force-directed · python · letsplot · anyplot.ai"
title_size = 16

plot = (
    ggplot()
    + geom_segment(
        aes(x=X, y=Y, xend=X_END, yend=Y_END, size=EDGE_SIZE, alpha=EDGE_ALPHA),
        data=edges,
        color=EDGE_COLOR,
        tooltips="none",
    )
    + geom_point(
        aes(x=X, y=Y, color=TEAM, size=NODE_SIZE),
        data=nodes,
        stroke=1.0,
        alpha=0.92,
        tooltips=layer_tooltips().title(f"@{NAME}").line(f"{TEAM}: @{TEAM}").line(f"{CONNECTIONS}: @{CONNECTIONS}"),
    )
    + geom_label(
        aes(x=LABEL_X, y=LABEL_Y, label=NAME),
        data=hubs,
        size=4.2,
        fontface="bold",
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_size=0,
        label_padding=0.2,
        tooltips="none",
    )
    + scale_color_manual(values=IMPRINT_PALETTE, name=TEAM)
    + scale_size_identity(guide="none")
    + scale_alpha_identity(guide="none")
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=x_limits)
    + scale_y_continuous(limits=y_limits)
    + labs(title=TITLE, caption=CAPTION)
    + ggsize(600, 600)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        plot_caption=element_text(size=10, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_position=(0.02, 0.78),
        legend_justification=(0, 1),
    )
)

# The fixed aspect leaves canvas strips transparent: a one-panel grid paints the whole page
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save: ggsize(600, 600) x scale=4 -> 2400 x 2400 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
