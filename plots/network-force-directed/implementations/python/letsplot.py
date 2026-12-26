"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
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
    geom_label,
    geom_point,
    geom_segment,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_identity,
    scale_fill_manual,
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
PANEL_W, PANEL_H = 2300, 2060  # the plotting panel in final pixels; the layout is built in these units
MARGIN = 90  # keeps every disc inside the panel
HUBS_PER_TEAM = 3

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
# One line per linked pair: repeated rows of the same pair (either direction) count once, with their weights added up
pairs = pd.DataFrame(
    {
        "a": np.minimum(df[SOURCE].map(index), df[TARGET].map(index)),
        "b": np.maximum(df[SOURCE].map(index), df[TARGET].map(index)),
        WEIGHT: df[WEIGHT],
    }
)
pairs = pairs.groupby(["a", "b"], sort=False, as_index=False)[WEIGHT].sum()
src = pairs["a"].to_numpy()
tgt = pairs["b"].to_numpy()
team_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_TEAM], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_TEAM], strict=True)),
}
degrees = np.bincount(np.concatenate([src, tgt]), minlength=n)

# Disc size in lets-plot units; the rendered diameter is about 19 + 8.7 * size final pixels
sizes = 3.5 + 7.0 * degrees / max(1, degrees.max())
radius = (19 + 8.7 * sizes) / 2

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

# Stretch the layout over the panel, in pixels
low, high = np.array([MARGIN, MARGIN]), np.array([PANEL_W - MARGIN, PANEL_H - MARGIN])
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = low + (positions - pos_min) / (pos_max - pos_min + 1e-6) * (high - low)

# Clearance pass on the layout: no two discs touch and no line runs behind a disc it does not join.
# Only nodes move, along the layout's own freedom; each line still joins its two nodes
GAP = 10
others = (np.arange(n)[None, :] != src[:, None]) & (np.arange(n)[None, :] != tgt[:, None])
# (the work per pass grows with lines x nodes, so a very large table gets fewer passes)
for _ in range(int(min(400, 4e6 // max(1, len(src) * n)))):
    moved = 0
    delta = positions[:, None, :] - positions[None, :, :]
    gap_dist = np.maximum(np.linalg.norm(delta, axis=2), 1e-6)
    need = radius[:, None] + radius[None, :] + GAP
    close = (gap_dist < need) & ~np.eye(n, dtype=bool)
    push = np.where(close, (need - gap_dist) / gap_dist / 2, 0)[:, :, None] * delta
    positions += push.sum(axis=1)
    moved += close.sum() // 2
    # Distance from every disc centre to every line
    a_pt, b_pt = positions[src], positions[tgt]
    ab = b_pt - a_pt
    t = np.clip(
        ((positions[None] - a_pt[:, None]) * ab[:, None]).sum(axis=2) / np.maximum((ab**2).sum(axis=1), 1e-9)[:, None],
        0,
        1,
    )
    foot = a_pt[:, None] + t[:, :, None] * ab[:, None]
    off = positions[None] - foot
    off_dist = np.maximum(np.linalg.norm(off, axis=2), 1e-6)
    hit = (off_dist < radius[None, :] + GAP) & others
    shift = np.where(hit, (radius[None, :] + GAP - off_dist) / off_dist, 0)[:, :, None] * off
    positions += 0.6 * shift.sum(axis=0)
    # the two ends of a crossed line move the other way, so a line sweeps off the disc
    ends = -0.2 * shift.sum(axis=1)
    np.add.at(positions, src, ends)
    np.add.at(positions, tgt, ends)
    moved += hit.sum()
    positions = np.clip(positions, low, high)
    if moved == 0:
        break

# Plot frames: derived columns are named once here
X, Y, X_END, Y_END = "x", "y", "x_end", "y_end"
EDGE_SIZE, EDGE_ALPHA, NODE_SIZE, CONNECTIONS = "edge_size", "edge_alpha", "node_size", "Connections"
TEAM, NAME, LABEL, LABEL_X, LABEL_Y = "Team", "Name", "label", "label_x", "label_y"

# Edge width and opacity follow weights on a 0 to 1 scale; weights on a larger scale are divided by the largest
weight = pairs[WEIGHT].to_numpy() / max(1.0, pairs[WEIGHT].max())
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
nodes = pd.DataFrame(
    {
        X: positions[:, 0],
        Y: positions[:, 1],
        NAME: [str(node) for node in ids],
        TEAM: [team_by_node[node] for node in ids],
        CONNECTIONS: degrees,
        NODE_SIZE: sizes,
    }
)

# Names of the best-connected people of each team, each placed right beside its own disc: the first of
# the candidate spots around the disc that is clear of every disc, every placed name and the panel edge
# and crosses the fewest lines
LABEL_FONT = 5.5  # geom_label size; draws about 8 final pixels per unit
text_h = 8 * LABEL_FONT + 26
hub_rows = nodes.sort_values(CONNECTIONS, ascending=False, kind="stable").groupby(TEAM, sort=False).head(HUBS_PER_TEAM)
hub_ids = hub_rows.sort_values(CONNECTIONS, ascending=False, kind="stable").index
# sample points along the lines, to count what a name box would cover
frac = np.linspace(0, 1, 60)[None, :, None]
line_pts = (positions[src][:, None] * (1 - frac) + positions[tgt][:, None] * frac).reshape(-1, 2)
placed = []
label_xy = {}
for i in hub_ids:
    text_w = 0.6 * 8 * LABEL_FONT * len(nodes.at[i, NAME]) + 26
    best = None
    for ring, extra in enumerate((10, 24, 44)):
        for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
            # centre of the box, `extra` pixels past the disc in direction (sx, sy)
            reach = radius[i] + extra
            cx = positions[i, 0] + sx * (reach * (0.75 if sy else 1) + text_w / 2)
            cy = positions[i, 1] + sy * (reach * (0.75 if sx else 1) + text_h / 2)
            box = (cx - text_w / 2, cx + text_w / 2, cy - text_h / 2, cy + text_h / 2)
            nearest = np.stack(
                [np.clip(positions[:, 0], box[0], box[1]), np.clip(positions[:, 1], box[2], box[3])], axis=1
            )
            # the box keeps clear of every other disc by a margin, so the name reads as its own node's
            margin = np.where(np.arange(n) == i, 4, 22)
            disc_hits = (np.linalg.norm(nearest - positions, axis=1) < radius + margin).sum()
            label_hits = sum(
                abs(cx - px) < (text_w + pw) / 2 + 4 and abs(cy - py) < (text_h + ph) / 2 + 4
                for px, py, pw, ph in placed
            )
            outside = box[0] < 10 or box[1] > PANEL_W - 10 or box[2] < 10 or box[3] > PANEL_H - 10
            line_hits = (
                (line_pts[:, 0] > box[0])
                & (line_pts[:, 0] < box[1])
                & (line_pts[:, 1] > box[2])
                & (line_pts[:, 1] < box[3])
            ).sum()
            score = 1000 * (disc_hits + label_hits + outside) + 0.3 * line_hits + 40 * ring + 90 * (sx != 0 and sy != 0)
            if best is None or score < best[0]:
                best = (score, cx, cy)
    placed.append((best[1], best[2], text_w, text_h))
    label_xy[i] = (best[1], best[2])
nodes[LABEL] = ""
nodes[LABEL_X], nodes[LABEL_Y] = nodes[X], nodes[Y]
for i, (lx, ly) in label_xy.items():
    nodes.loc[i, [LABEL, LABEL_X, LABEL_Y]] = [nodes.at[i, NAME], lx, ly]
labels = nodes[nodes[LABEL] != ""]

CAPTION = "Line = friendship · line width and opacity = its strength · node size = number of connections"

# Title: len("network-force-directed · python · letsplot · anyplot.ai") = 55 < 67, no scaling
TITLE = "network-force-directed · python · letsplot · anyplot.ai"
title_size = 16
team_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(nodes[TEAM].nunique())]

plot = (
    ggplot()
    + geom_segment(
        aes(x=X, y=Y, xend=X_END, yend=Y_END, size=EDGE_SIZE, alpha=EDGE_ALPHA),
        data=edges,
        color=EDGE_COLOR,
        tooltips="none",
    )
    + geom_point(
        aes(x=X, y=Y, fill=TEAM, size=NODE_SIZE),
        data=nodes,
        shape=21,
        color=PAGE_BG,
        stroke=1.0,
        tooltips=layer_tooltips().title(f"@{NAME}").line(f"{TEAM}: @{TEAM}").line(f"{CONNECTIONS}: @{CONNECTIONS}"),
    )
    + geom_label(
        aes(x=LABEL_X, y=LABEL_Y, label=LABEL),
        data=labels,
        size=LABEL_FONT,
        fontface="bold",
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_size=0,
        label_padding=0.3,
        tooltips="none",
    )
    + scale_fill_manual(values=team_colors, name=TEAM)
    + scale_size_identity(guide="none")
    + scale_alpha_identity(guide="none")
    + scale_x_continuous(limits=[0, PANEL_W], expand=[0, 0])
    + scale_y_continuous(limits=[0, PANEL_H], expand=[0, 0])
    + labs(title=TITLE, caption=CAPTION)
    + ggsize(600, 600)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=title_size, face="bold", color=INK),
        plot_caption=element_text(size=11, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
        panel_grid=element_blank(),
        tooltip=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        tooltip_text=element_text(color=INK),
        tooltip_title_text=element_text(color=INK),
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_position="bottom",
        legend_direction="horizontal",
    )
)

# A one-panel grid paints the whole page in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save: ggsize(600, 600) x scale=4 -> 2400 x 2400 px
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
