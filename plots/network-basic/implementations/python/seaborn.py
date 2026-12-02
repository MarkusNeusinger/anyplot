""" anyplot.ai
network-basic: Basic Network Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 78/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per community in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    context="talk",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
PERSON = "Person"  # role: nodes
COMMUNITY = "Community"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv"),
# and a nodes table with one row per person and its community
np.random.seed(42)
people = {
    "Team A": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Team B": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Team C": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "Team D": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
nodes = pd.DataFrame(
    [(person, team) for team, members in people.items() for person in members], columns=[PERSON, COMMUNITY]
)
# Friendship connections as index pairs into the node table: within the teams, then across them.
# The direct Team A <-> Team D bridges close the A-B-C-D chain into a loop, which pulls the
# force-directed layout into a rounder shape instead of stretching it diagonally.
pairs = [
    (0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4),
    (5, 6), (5, 7), (6, 8), (7, 8), (7, 9), (8, 9),
    (10, 11), (10, 12), (11, 13), (12, 13), (12, 14), (13, 14),
    (15, 16), (15, 17), (16, 18), (17, 18), (17, 19), (18, 19),
    (0, 5), (4, 10), (9, 15), (14, 19), (2, 6), (8, 11), (13, 16),
    (3, 17), (4, 15),
]  # fmt: skip
df = pd.DataFrame({SOURCE: [nodes[PERSON][i] for i, _ in pairs], TARGET: [nodes[PERSON][j] for _, j in pairs]})

# Plot: reads only df, nodes and the constants above
names = nodes[PERSON].tolist()
n = len(names)
index = {name: i for i, name in enumerate(names)}
edge_src = df[SOURCE].map(index).to_numpy()
edge_tgt = df[TARGET].map(index).to_numpy()
degree = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)

# Force-directed (Fruchterman-Reingold) spring layout, vectorized with numpy
k = 0.4  # optimal inter-node distance
positions = np.random.rand(n, 2) * 2 - 1

iterations = 600
for iteration in range(iterations):
    delta = positions[:, np.newaxis, :] - positions[np.newaxis, :, :]
    dist = np.linalg.norm(delta, axis=-1)
    np.fill_diagonal(dist, np.inf)  # ignore self-repulsion
    dist = np.maximum(dist, 0.01)
    displacement = ((k * k / dist**2)[..., np.newaxis] * delta).sum(axis=1)

    edge_delta = positions[edge_src] - positions[edge_tgt]
    edge_dist = np.maximum(np.linalg.norm(edge_delta, axis=-1), 0.01)
    attraction = (edge_dist / k)[:, np.newaxis] * edge_delta
    np.add.at(displacement, edge_src, -attraction)
    np.add.at(displacement, edge_tgt, attraction)

    cooling = 1 - iteration / iterations
    disp_norm = np.linalg.norm(displacement, axis=1, keepdims=True)
    unit = np.divide(displacement, disp_norm, out=np.zeros_like(displacement), where=disp_norm > 0)
    positions += unit * np.minimum(disp_norm, 0.1 * cooling)

# Center on the bounding box (not the mean) and scale uniformly (not per-axis)
# so inter-node distances stay undistorted once drawn on the square canvas below
bbox_min, bbox_max = positions.min(axis=0), positions.max(axis=0)
positions -= (bbox_min + bbox_max) / 2
positions /= (bbox_max - bbox_min).max() / 1.7

df_nodes = nodes.assign(x=positions[:, 0], y=positions[:, 1], degree=degree)
communities = df_nodes[COMMUNITY].unique().tolist()

# Square canvas: a force-directed layout has no preferred horizontal axis
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
ax.set_aspect("equal", adjustable="box")

# Draw edges beneath the nodes
for src, tgt in zip(edge_src, edge_tgt, strict=True):
    ax.plot(
        [positions[src, 0], positions[tgt, 0]],
        [positions[src, 1], positions[tgt, 1]],
        color=INK_SOFT,
        linewidth=1.5,
        alpha=0.35,
        zorder=1,
    )

# Draw nodes with seaborn — hue for community, size for degree
sns.scatterplot(
    data=df_nodes,
    x="x",
    y="y",
    hue=COMMUNITY,
    hue_order=communities,
    size="degree",
    sizes=(190, 400),
    palette=IMPRINT_PALETTE[: len(communities)],
    edgecolor=PAGE_BG,
    linewidth=2,
    alpha=0.95,
    legend="brief",
    ax=ax,
    zorder=2,
)

# Labels sit just below each node, so text color never clashes with the node fill
text_artists = [
    ax.text(
        row["x"],
        row["y"] - 0.09,
        row[PERSON],
        fontsize=10,
        fontweight="bold",
        ha="center",
        va="top",
        color=INK,
        zorder=3,
    )
    for _, row in df_nodes.iterrows()
]

title = "network-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
# Fit the view tightly around the network (plus margin for nodes/labels) so the
# square canvas isn't mostly empty around an off-center force-directed layout
margin = 0.2
ax.set_xlim(positions[:, 0].min() - margin, positions[:, 0].max() + margin)
# Extra headroom on top keeps the community legend clear of the topmost node
ax.set_ylim(positions[:, 1].min() - margin - 0.09, positions[:, 1].max() + margin + 0.35)
ax.axis("off")

# Keep only the community legend entries — drop the automatic size legend
handles, labels = ax.get_legend_handles_labels()
community_names = set(communities)
community_handles = [h for h, lbl in zip(handles, labels, strict=False) if lbl in community_names]
community_labels = [lbl for lbl in labels if lbl in community_names]
legend = ax.legend(
    community_handles,
    community_labels,
    loc="upper left",
    fontsize=8,
    framealpha=0.95,
    title=COMMUNITY,
    title_fontsize=10,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)

plt.tight_layout()

# Measure the actual rendered label boxes (after the view/layout is final) and
# nudge any that collide apart horizontally — cheaper than hand-tuning offsets
# per node, and it adapts automatically if the layout places different nodes
# close together on a re-run
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
inv = ax.transData.inverted()
label_boxes = [inv.transform_bbox(t.get_window_extent(renderer)) for t in text_artists]
for i in range(len(text_artists)):
    for j in range(i + 1, len(text_artists)):
        if not label_boxes[i].overlaps(label_boxes[j]):
            continue
        left, right = (i, j) if label_boxes[i].x0 < label_boxes[j].x0 else (j, i)
        overlap_x = min(label_boxes[left].x1, label_boxes[right].x1) - label_boxes[right].x0
        push = overlap_x / 2 + 0.01
        xl, yl = text_artists[left].get_position()
        xr, yr = text_artists[right].get_position()
        text_artists[left].set_position((xl - push, yl))
        text_artists[left].set_ha("right")
        text_artists[right].set_position((xr + push, yr))
        text_artists[right].set_ha("left")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
