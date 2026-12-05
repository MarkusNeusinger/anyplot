"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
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
    geom_point,
    geom_segment,
    geom_text,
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

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
WEIGHT = "Weight"  # role: weight
SOURCE_TEAM = "Source team"  # role: source_group
TARGET_TEAM = "Target team"  # role: target_group
SOURCE_NAME = "Source name"  # role: extra
TARGET_NAME = "Target name"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
# 50-node social network with 3 communities; one row per friendship
np.random.seed(42)
community_sizes = [18, 17, 15]
community_names = ["Engineering", "Marketing", "Sales"]
team_of = [name for name, size in zip(community_names, community_sizes, strict=True) for _ in range(size)]
bounds = np.cumsum([0, *community_sizes])
names = [
    *["Ava", "Ben", "Chloe", "Dan", "Eli", "Fay", "Gus", "Hana", "Ivan", "Jade", "Kai", "Lena", "Max"],
    *["Nora", "Omar", "Pia", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Vik", "Wes", "Xena", "Yuki", "Zane"],
    *["Abby", "Bruno", "Cleo", "Dev", "Elsa", "Finn", "Gwen", "Hugo", "Iris", "Jon", "Kira", "Leo", "Mia"],
    *["Nico", "Opal", "Paul", "Rae", "Sid", "Tess", "Ugo", "Vera", "Will", "Yara", "Zoe"],
]
rows = []
for start, end in zip(bounds[:-1], bounds[1:], strict=True):
    for i in range(start, end):
        for j in range(i + 1, end):
            if np.random.random() < 0.3:
                rows.append((i, j, np.random.uniform(0.5, 1.0)))
for src, tgt in [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]:
    rows.append((src, tgt, np.random.uniform(0.2, 0.5)))
df = pd.DataFrame(rows, columns=[SOURCE, TARGET, WEIGHT])
df[SOURCE_TEAM] = [team_of[i] for i in df[SOURCE]]
df[TARGET_TEAM] = [team_of[i] for i in df[TARGET]]
df[SOURCE_NAME] = [names[i] for i in df[SOURCE]]
df[TARGET_NAME] = [names[i] for i in df[TARGET]]

# Plot
# Nodes come from the edge list, in id order
ids = np.unique(df[[SOURCE, TARGET]].to_numpy())
n = len(ids)
index = {node: i for i, node in enumerate(ids)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
name_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_NAME], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_NAME], strict=True)),
}
team_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_TEAM], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_TEAM], strict=True)),
}

# Force-directed layout (Fruchterman-Reingold)
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5
iterations = 200
for iteration in range(iterations):
    # Repulsion between every pair of nodes
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    np.fill_diagonal(dist, np.inf)
    displacement = ((k * k / dist**2)[..., None] * diff).sum(axis=1)
    # Attraction along every edge
    diff = positions[src] - positions[tgt]
    dist = np.maximum(np.linalg.norm(diff, axis=1), 0.01)
    attractive = (dist / k)[:, None] * diff
    np.subtract.at(displacement, src, attractive)
    np.add.at(displacement, tgt, attractive)
    # Move each node by its displacement, capped by the cooling temperature
    temperature = 1 - iteration / iterations
    disp_norm = np.linalg.norm(displacement, axis=1, keepdims=True)
    step = np.minimum(disp_norm, 0.15 * temperature) / np.where(disp_norm > 0, disp_norm, 1)
    positions += displacement * step

# Normalize positions to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Plot frames: derived columns are named once here
X, Y, X_END, Y_END = "x", "y", "x_end", "y_end"
EDGE_SIZE, EDGE_ALPHA, NODE_SIZE, CONNECTIONS = "edge_size", "edge_alpha", "node_size", "Connections"
TEAM, NAME = "Team", "Name"

edges = pd.DataFrame(
    {
        X: positions[src, 0],
        Y: positions[src, 1],
        X_END: positions[tgt, 0],
        Y_END: positions[tgt, 1],
        EDGE_SIZE: 0.3 + df[WEIGHT].to_numpy() * 0.9,
        EDGE_ALPHA: 0.15 + df[WEIGHT].to_numpy() * 0.35,
    }
)
degrees = np.bincount(np.concatenate([src, tgt]), minlength=n)
nodes = pd.DataFrame(
    {
        X: positions[:, 0],
        Y: positions[:, 1],
        TEAM: [team_by_node[node] for node in ids],
        CONNECTIONS: degrees,
        NODE_SIZE: 4 + degrees * 0.9,
        NAME: [name_by_node[node] for node in ids],
    }
)

# Label the best-connected node of each team: of 12 directions around its marker, take the one
# whose label footprint stays farthest from every other node and every edge
hubs = nodes.loc[nodes.groupby(TEAM)[CONNECTIONS].idxmax()].copy()
node_xy = nodes[[X, Y]].to_numpy()
node_radius = 0.0025 * nodes[NODE_SIZE].to_numpy()
seg_a, seg_b = edges[[X, Y]].to_numpy(), edges[[X_END, Y_END]].to_numpy()
seg_ab = seg_b - seg_a
angles = np.radians(np.arange(0, 360, 30))
footprint = np.array([-0.045, -0.022, 0.0, 0.022, 0.045])
for hub in hubs.index:
    best_clearance = -np.inf
    for angle in angles:
        reach = 0.03 + 0.0025 * hubs.loc[hub, NODE_SIZE]
        centre = hubs.loc[hub, [X, Y]].to_numpy(dtype=float) + reach * np.array([np.cos(angle), np.sin(angle)])
        probes = centre + np.column_stack([footprint, np.zeros_like(footprint)])
        gap = np.linalg.norm(probes[:, None] - node_xy[None], axis=2) - node_radius[None]
        gap[:, hub] = np.inf
        t = np.clip(((probes[:, None] - seg_a[None]) * seg_ab[None]).sum(2) / (seg_ab**2).sum(1)[None], 0, 1)
        edge_gap = np.linalg.norm(probes[:, None] - (seg_a[None] + t[..., None] * seg_ab[None]), axis=2)
        clearance = min(gap.min(), edge_gap.min())
        if clearance > best_clearance:
            best_clearance, best_centre = clearance, centre
    hubs.loc[hub, [X, Y]] = best_centre

# Title: len("network-force-directed · python · letsplot · anyplot.ai") = 55 < 67, no scaling
TITLE = "network-force-directed · python · letsplot · anyplot.ai"
title_size = 16

pad = 0.05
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
        tooltips=layer_tooltips().line(f"{TEAM}: @{TEAM}").line(f"{CONNECTIONS}: @{CONNECTIONS}"),
    )
    + geom_text(aes(x=X, y=Y, label=NAME), data=hubs, color=INK, size=5, fontface="bold", tooltips="none")
    + scale_color_manual(values=IMPRINT_PALETTE, name=TEAM)
    + scale_size_identity(guide="none")
    + scale_alpha_identity(guide="none")
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(nodes[X].min() - pad, nodes[X].max() + pad))
    + scale_y_continuous(limits=(nodes[Y].min() - pad, nodes[Y].max() + pad))
    + labs(title=TITLE, caption="Node size: number of connections · Edge width and darkness: friendship strength")
    + ggsize(600, 600)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        plot_caption=element_text(size=11, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid=element_blank(),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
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
