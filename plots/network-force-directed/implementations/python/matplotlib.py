""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os
import pathlib

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.transforms import IdentityTransform


OUTPUT_DIR = pathlib.Path(__file__).parent

# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
HUBS_PER_GROUP = 3  # best-connected nodes of each group that get a printed name

# Columns: set these to your table's column names
SOURCE = "Recipe A"  # role: source
TARGET = "Recipe B"  # role: target
SOURCE_GROUP = "Kind A"  # role: source_group
TARGET_GROUP = "Kind B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Invented cookbook: 34 recipes in four kinds of dish; two recipes are linked when they share main ingredients
rng = np.random.default_rng(7)
kinds = {
    "Soup": [
        "Roasted Carrot Soup",
        "Smoky Lentil Soup",
        "Leek Potato Soup",
        "Miso Pumpkin Soup",
        "Tomato Basil Soup",
        "Barley Mushroom Soup",
        "Chilled Pea Soup",
        "Fennel Bean Soup",
        "Ginger Squash Soup",
    ],
    "Salad": [
        "Beet Feta Salad",
        "Citrus Fennel Salad",
        "Quinoa Herb Salad",
        "Orzo Olive Salad",
        "Pear Walnut Salad",
        "Charred Corn Salad",
        "Radish Mint Salad",
        "Chickpea Crunch Salad",
        "Peach Burrata Salad",
    ],
    "Tart": [
        "Lemon Curd Tart",
        "Onion Gruyère Tart",
        "Plum Almond Tart",
        "Tomato Pesto Tart",
        "Leek Goat Tart",
        "Apple Frangipane Tart",
        "Fig Honey Tart",
        "Spinach Feta Tart",
    ],
    "Dessert": [
        "Chocolate Pot",
        "Cardamom Rice Pudding",
        "Pear Sorbet",
        "Honey Panna Cotta",
        "Mango Lassi Cake",
        "Coffee Tiramisu",
        "Orange Olive Cake",
        "Berry Pavlova",
    ],
}
kind_of = {recipe: kind for kind, recipes in kinds.items() for recipe in recipes}
popularity = {recipe: rng.gamma(1.6, 1.0) for recipe in kind_of}
links = set()
for recipes in kinds.values():
    for a in range(len(recipes)):
        for b in range(a + 1, len(recipes)):
            if rng.random() < 0.3 * (popularity[recipes[a]] * popularity[recipes[b]]) ** 0.5:
                links.add((recipes[a], recipes[b]))
everyone = list(kind_of)
while sum(kind_of[a] != kind_of[b] for a, b in links) < 13:
    a, b = rng.choice(everyone, size=2, replace=False)
    if kind_of[a] != kind_of[b] and (b, a) not in links:
        links.add((a, b))
for recipe in everyone:
    if not any(recipe in pair for pair in links):
        mates = [r for r in kinds[kind_of[recipe]] if r != recipe]
        links.add((recipe, mates[rng.integers(len(mates))]))
links = sorted(links, key=lambda pair: (everyone.index(pair[0]), everyone.index(pair[1])))
df = pd.DataFrame(
    {
        SOURCE: [a for a, _ in links],
        TARGET: [b for _, b in links],
        SOURCE_GROUP: [kind_of[a] for a, _ in links],
        TARGET_GROUP: [kind_of[b] for _, b in links],
    }
)

# Plot: reads only df and the constants above
df = df.dropna()
nodes = list(dict.fromkeys([*df[SOURCE], *df[TARGET]]))
index = {name: i for i, name in enumerate(nodes)}
group_of = {
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
}
groups = list(dict.fromkeys([*df[SOURCE_GROUP], *df[TARGET_GROUP]]))
group_color = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
is_bridge = (df[SOURCE_GROUP] != df[TARGET_GROUP]).to_numpy()
n = len(nodes)
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)

# Canvas: 3200×1800 px (landscape 16:9); the network sits in a fixed axes box so its size in points is known
DPI = 400
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=DPI, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_position([0.02, 0.2, 0.96, 0.72])
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.02, 1.02)
ax.axis("off")
fig.draw_without_rendering()
box = ax.get_window_extent()
span = np.array([box.width, box.height]) / 1.04  # pixels per unit of layout coordinate
node_sizes = 90 + degree * 22
node_radius = np.sqrt(node_sizes) / 2 * DPI / 72 + 2  # marker radius plus outline, in pixels

# Force-directed layout (Fruchterman-Reingold, 200 iterations); several starts are tried and the one
# whose lines pass behind the fewest other nodes, with the fewest touching nodes, is kept
k = 0.5
best_score = None
for seed in range(60):
    start = np.random.default_rng(seed)
    positions = start.random((n, 2)) * 2 - 1
    for iteration in range(200):
        diff = positions[:, None, :] - positions[None, :, :]
        dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
        displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
        pull = positions[src] - positions[tgt]
        pull_dist = np.maximum(np.linalg.norm(pull, axis=1), 0.01)
        attractive_force = (pull_dist**2 / k / pull_dist)[:, None] * pull
        np.add.at(displacement, src, -attractive_force)
        np.add.at(displacement, tgt, attractive_force)
        step = np.linalg.norm(displacement, axis=1)
        step_cap = 0.15 * (1 - iteration / 200)
        positions += displacement / np.maximum(step, 1e-12)[:, None] * np.minimum(step, step_cap)[:, None]
    low, high = positions.min(axis=0), positions.max(axis=0)
    positions = (positions - low) / (high - low + 1e-6) * 0.96 + 0.02

    pixels = positions * span
    seg_start, seg_vec = pixels[src], pixels[tgt] - pixels[src]
    seg_len2 = np.maximum((seg_vec**2).sum(axis=1), 1e-9)
    rel = pixels[None, :, :] - seg_start[:, None, :]
    along = np.clip((rel * seg_vec[:, None, :]).sum(axis=2) / seg_len2[:, None], 0, 1)
    gap = np.linalg.norm(rel - along[:, :, None] * seg_vec[:, None, :], axis=2)
    own = np.zeros_like(gap, dtype=bool)
    own[np.arange(len(src)), src] = True
    own[np.arange(len(src)), tgt] = True
    behind = ((gap < node_radius[None, :] + 4) & ~own).sum()
    centre_gap = np.linalg.norm(pixels[:, None, :] - pixels[None, :, :], axis=2)
    touching = ((centre_gap < node_radius[:, None] + node_radius[None, :]) & ~np.eye(n, dtype=bool)).sum() / 2
    score = 10 * behind + touching
    if best_score is None or score < best_score:
        best_score, best_positions = score, positions.copy()
positions = best_positions
pixels = np.array([box.x0, box.y0]) + (positions + 0.02) * span

# Edges: one width for all, kinds of dish told apart by dash and tone only
segments = np.stack([positions[src], positions[tgt]], axis=1)
ax.add_collection(LineCollection(segments[~is_bridge], colors=INK_SOFT, linewidths=0.9, alpha=0.5, zorder=1))
ax.add_collection(
    LineCollection(segments[is_bridge], colors=INK_MUTED, linewidths=0.9, alpha=0.95, linestyle=(0, (4, 2.5)), zorder=1)
)

# Nodes sized by number of links, colored by kind
node_colors = [group_color[group_of[name]] for name in nodes]
ax.scatter(
    positions[:, 0],
    positions[:, 1],
    s=node_sizes,
    c=node_colors,
    edgecolors=PAGE_BG,
    linewidths=1.2,
    alpha=0.95,
    zorder=2,
)

# Name the best-connected nodes of each kind beside them, on the spot that is clear of nodes and other names
label_size = 8
probe = ax.text(0, 0, "Hg", fontsize=label_size, fontweight="bold")
fig.draw_without_rendering()
line_height = probe.get_window_extent().height
probe.remove()
fig_box = fig.bbox
limits = np.array([0.012 * fig_box.width, 0.2 * fig_box.height, 0.988 * fig_box.width, 0.935 * fig_box.height])
hubs = [
    hub
    for g in groups
    for hub in sorted((i for i, name in enumerate(nodes) if group_of[name] == g), key=lambda m: -degree[m])[
        :HUBS_PER_GROUP
    ]
]
hubs.sort(key=lambda m: -degree[m])
angles = np.linspace(0, 2 * np.pi, 36, endpoint=False)
placed = []
for hub in hubs:
    text = ax.text(0, 0, nodes[hub], fontsize=label_size, fontweight="bold")
    fig.draw_without_rendering()
    width, height = text.get_window_extent().width + 6, line_height * 1.1
    best_cost, best_centre, best_ring = None, None, 0
    for ring, offset in enumerate([4, 14, 30, 50, 75, 105]):
        for angle in angles:
            direction = np.array([np.cos(angle), np.sin(angle)])
            centre = pixels[hub] + direction * (node_radius[hub] + offset) + direction * np.array([width, height]) / 2
            lo, hi = centre - np.array([width, height]) / 2, centre + np.array([width, height]) / 2
            nearest = np.clip(pixels, lo, hi)
            on_node = (np.linalg.norm(nearest - pixels, axis=1) < node_radius + 5).sum()
            on_name = sum(
                (lo[0] < p_hi[0] + 4) and (hi[0] > p_lo[0] - 4) and (lo[1] < p_hi[1] + 2) and (hi[1] > p_lo[1] - 2)
                for p_lo, p_hi in placed
            )
            outside = lo[0] < limits[0] or lo[1] < limits[1] or hi[0] > limits[2] or hi[1] > limits[3]
            # a name that sits as close to another node as to its own would not clearly belong to one
            gap_to_box = np.linalg.norm(nearest - pixels, axis=1) - node_radius
            rivals = np.delete(gap_to_box, hub)
            ambiguous = (rivals < gap_to_box[hub] + 28).sum() + (rivals < 22).sum()
            cost = 1000 * (on_node + on_name + outside) + 40 * ring + 2 * abs(np.sin(angle)) + 35 * ambiguous
            if best_cost is None or cost < best_cost:
                best_cost, best_centre, best_ring = cost, centre, ring
    placed.append((best_centre - np.array([width, height]) / 2, best_centre + np.array([width, height]) / 2))
    corner = np.clip(pixels[hub], placed[-1][0], placed[-1][1])
    if np.linalg.norm(corner - pixels[hub]) - node_radius[hub] > 12:  # a name away from its node gets a short line
        reach = pixels[hub] + (corner - pixels[hub]) / np.linalg.norm(corner - pixels[hub]) * node_radius[hub]
        ax.add_line(
            Line2D(*zip(reach, corner, strict=True), transform=IdentityTransform(), color=INK, linewidth=0.8, zorder=3)
        )
    text.set_transform(IdentityTransform())
    text.set_position(tuple(best_centre))
    text.set_ha("center")
    text.set_va("center")
    text.set_color(INK)
    text.set_zorder(4)
    text.set_path_effects([patheffects.withStroke(linewidth=2.8, foreground=PAGE_BG)])
    text.set_in_layout(False)

title = "network-force-directed · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.975)

# Legend in one row below the network, caption below it
legend_handles = [
    ax.scatter([], [], c=group_color[g], s=90, edgecolors=PAGE_BG, linewidths=1.2, label=g) for g in groups
]
leg = fig.legend(
    handles=legend_handles,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.075),
    ncol=len(groups),
    fontsize=9,
    framealpha=0.95,
    fancybox=True,
    columnspacing=2.2,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.text(
    0.5,
    0.02,
    "Line = two recipes share at least two main ingredients · dashed = different kinds of dish · "
    "node size = number of links",
    ha="center",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
)

plt.savefig(OUTPUT_DIR / f"plot-{THEME}.png", dpi=DPI, facecolor=PAGE_BG)
