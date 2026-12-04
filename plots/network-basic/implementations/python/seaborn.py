"""anyplot.ai
network-basic: Basic Network Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source community"  # role: source_group
TARGET_GROUP = "Target community"  # role: target_group
PERSON = "Person"  # role: extra
COMMUNITY = "Community"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
np.random.seed(42)
people = {
    "Design": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Engineering": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Marketing": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "Sales": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
team_of = {person: team for team, members in people.items() for person in members}
names_in_order = [person for members in people.values() for person in members]
# Friendship connections as index pairs into the people list: within the teams, then across them.
# The direct Design <-> Sales bridges close the A-B-C-D chain into a loop, which pulls the
# force-directed layout into a rounder shape instead of stretching it diagonally.
pairs = [
    (0, 1), (0, 2), (1, 2), (1, 3), (2, 4), (3, 4),
    (5, 6), (5, 7), (6, 8), (7, 8), (7, 9), (8, 9),
    (10, 11), (10, 12), (11, 13), (12, 13), (12, 14), (13, 14),
    (15, 16), (15, 17), (16, 18), (17, 18), (17, 19), (18, 19),
    (0, 5), (4, 10), (9, 15), (14, 19), (2, 6), (8, 11), (13, 16),
    (3, 17), (4, 15),
]  # fmt: skip
df = pd.DataFrame(
    {
        SOURCE: [names_in_order[i] for i, _ in pairs],
        TARGET: [names_in_order[j] for _, j in pairs],
        SOURCE_GROUP: [team_of[names_in_order[i]] for i, _ in pairs],
        TARGET_GROUP: [team_of[names_in_order[j]] for _, j in pairs],
    }
)

# Plot: reads only df and the constants above
# Nodes are the distinct names of the edge list, in order of first appearance
node_names = pd.unique(np.column_stack([df[SOURCE], df[TARGET]]).ravel())
group_of = dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)) | dict(zip(df[TARGET], df[TARGET_GROUP], strict=True))
nodes = pd.DataFrame({PERSON: node_names, COMMUNITY: [group_of[name] for name in node_names]})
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

# Labels start below each node; their final spot is chosen after the layout is fixed
text_artists = [
    ax.text(row["x"], row["y"], row[PERSON], fontsize=10, fontweight="bold", color=INK, zorder=3)
    for _, row in df_nodes.iterrows()
]

title = "network-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
# Fit the view tightly around the network (plus margin for nodes/labels) so the
# square canvas isn't mostly empty around an off-center force-directed layout
margin = 0.2
ax.set_xlim(positions[:, 0].min() - margin, positions[:, 0].max() + margin)
ax.set_ylim(positions[:, 1].min() - margin, positions[:, 1].max() + margin)
ax.axis("off")

# Keep only the community legend entries — drop the automatic size legend
handles, labels = ax.get_legend_handles_labels()
community_names = set(communities)
community_handles = [h for h, lbl in zip(handles, labels, strict=False) if lbl in community_names]
community_labels = [lbl for lbl in labels if lbl in community_names]
legend = ax.legend(
    community_handles,
    community_labels,
    loc="lower left",
    fontsize=8,
    framealpha=0.95,
    title=COMMUNITY,
    title_fontsize=10,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)

fig.text(0.5, 0.025, "Node size = number of connections", ha="center", fontsize=9, color=INK_SOFT)
plt.tight_layout(rect=(0, 0.05, 1, 1))

# Place each label where it touches no node, edge or other label: try spots around
# the node and keep the one with the lowest overlap cost (labels move, nodes never do)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
to_px = ax.transData.transform
px_per_unit = to_px((1, 0))[0] - to_px((0, 0))[0]
node_px = to_px(positions)
node_radius = np.sqrt(ax.collections[0].get_sizes() / np.pi) * fig.dpi / 72 + 6
edge_samples = np.concatenate(
    [node_px[edge_src, None, :] * (1 - t) + node_px[edge_tgt, None, :] * t for t in np.linspace(0, 1, 40)], axis=1
)  # (edges, samples, 2)
placed = []
for i in np.argsort(-degree):
    best_cost, best_spot = np.inf, None
    for dist in (1.0, 1.25, 1.6):
        for dx, dy, ha, va in [
            (0, -1, "center", "top"), (0, 1, "center", "bottom"), (1, 0, "left", "center"),
            (-1, 0, "right", "center"), (1, -1, "left", "top"), (-1, -1, "right", "top"),
            (1, 1, "left", "bottom"), (-1, 1, "right", "bottom"),
        ]:  # fmt: skip
            gap = (node_radius[i] * dist) / px_per_unit
            text_artists[i].set_position((positions[i, 0] + dx * gap, positions[i, 1] + dy * gap))
            text_artists[i].set_ha(ha)
            text_artists[i].set_va(va)
            box = text_artists[i].get_window_extent(renderer).expanded(1.0, 1.0).padded(6)
            nearest = np.clip(node_px, [box.x0, box.y0], [box.x1, box.y1])
            node_hits = (np.linalg.norm(nearest - node_px, axis=1) < node_radius).sum()
            inside = (
                (edge_samples[..., 0] > box.x0) & (edge_samples[..., 0] < box.x1)
                & (edge_samples[..., 1] > box.y0) & (edge_samples[..., 1] < box.y1)
            )  # fmt: skip
            edge_hits = inside.any(axis=1).sum()
            label_hits = sum(box.overlaps(other) for other in placed)
            off_canvas = not (0 <= box.x0 and box.x1 <= fig.bbox.width and 0 <= box.y0 and box.y1 <= fig.bbox.height)
            cost = 1000 * (node_hits + label_hits + off_canvas) + 100 * edge_hits + 60 * dist
            if cost < best_cost:
                best_cost, best_spot = cost, (text_artists[i].get_position(), ha, va, box)
    text_artists[i].set_position(best_spot[0])
    text_artists[i].set_ha(best_spot[1])
    text_artists[i].set_va(best_spot[2])
    placed.append(best_spot[3])

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
