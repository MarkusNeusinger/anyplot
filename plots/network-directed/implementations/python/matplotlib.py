"""anyplot.ai
network-directed: Directed Network Graph
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def label_ink(fill):
    """Return the darker or lighter ink, whichever contrasts more with the node fill."""
    lin = [(v / 255) ** 2.2 for v in (int(fill[i : i + 2], 16) for i in (1, 3, 5))]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#1A1A17" if (lum + 0.05) / 0.06 > 1.05 / (lum + 0.05) else "#FAF8F1"


# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Module type"  # role: source_group
TARGET_GROUP = "Target type"  # role: target_group

# Data: replace df with your own edge list, for example df = pd.read_csv("edges.csv");
# Software package dependencies (an arrow points from the importing module to the one it imports)
module_type = {
    "main": "Core",
    "config": "Core",
    "database": "Core",
    "auth": "Api",
    "routes": "Api",
    "handlers": "Api",
    "validators": "Utils",
    "helpers": "Utils",
    "logger": "Utils",
    "cache": "Utils",
    "test_auth": "Tests",
    "test_routes": "Tests",
    "test_db": "Tests",
}
edge_pairs = [
    ("main", "config"),
    ("main", "database"),
    ("main", "routes"),
    ("main", "logger"),
    ("config", "validators"),
    ("database", "logger"),
    ("database", "config"),
    ("auth", "database"),
    ("auth", "validators"),
    ("auth", "logger"),
    ("routes", "auth"),
    ("routes", "handlers"),
    ("routes", "validators"),
    ("handlers", "database"),
    ("handlers", "helpers"),
    ("handlers", "logger"),
    ("validators", "helpers"),
    ("cache", "logger"),
    ("cache", "config"),
    ("test_auth", "auth"),
    ("test_routes", "routes"),
    ("test_db", "database"),
]
df = pd.DataFrame(edge_pairs, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(module_type)
df[TARGET_GROUP] = df[TARGET].map(module_type)

# Plot: reads only df and the constants above
group_of = {
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
}
names = list(group_of)
groups = list(dict.fromkeys(group_of.values()))
group_colors = {group: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, group in enumerate(groups)}
LAYER_GAP, ROW_GAP, MIN_ROW_GAP = 2.2, 2.08, 1.3
BEND_CANDIDATES = [0.0] + [sign * 0.05 * k for k in range(1, 25) for sign in (1, -1)]
BOX_W, BOX_H = 1.7, 0.75
CLEARANCE = BOX_H / 5
BEND_ROOM = 2.0  # how far an arc may run above or below the outer rows

# Layered layout: a node sits one column left of its nearest-to-the-sinks dependency, so arrows run left to right
height = dict.fromkeys(names, 0)
for _ in names:
    for source, target in zip(df[SOURCE], df[TARGET], strict=True):
        height[source] = max(height[source], min(height[target] + 1, len(names)))
n_layers = max(height.values()) + 1
depth = {name: n_layers - 1 - height[name] for name in names}
layers = [[name for name in names if depth[name] == level] for level in range(n_layers)]

# Order each column by the mean row of its neighbours in the previous column to limit crossings
rows = {name: i for i, name in enumerate(layers[0])}
for level in range(1, n_layers):
    incoming = {
        name: [rows[s] for s, t in zip(df[SOURCE], df[TARGET], strict=True) if t == name and s in rows]
        for name in layers[level]
    }
    layers[level].sort(key=lambda name: sum(incoming[name]) / len(incoming[name]) if incoming[name] else 0)
    rows.update({name: i for i, name in enumerate(layers[level])})


# Edges: one arrow style throughout, clipped to the node borders.
# Each edge takes the gentlest bend that keeps CLEARANCE from every box it does not join;
# when no bend does, the one that cuts into the boxes least.
def overlap_cost(source, target, rad):
    (x1, y1), (x2, y2) = positions[source], positions[target]
    cx, cy = (x1 + x2) / 2 + rad * (y2 - y1), (y1 + y2) / 2 - rad * (x2 - x1)
    t = np.linspace(0, 1, 120)
    px = (1 - t) ** 2 * x1 + 2 * t * (1 - t) * cx + t**2 * x2
    py = (1 - t) ** 2 * y1 + 2 * t * (1 - t) * cy + t**2 * y2
    cost = 0.0
    for name, (bx, by) in positions.items():
        if name not in (source, target):
            depth = np.minimum(BOX_W / 2 + CLEARANCE - abs(px - bx), BOX_H / 2 + CLEARANCE - abs(py - by))
            cost += max(depth.max(), 0)
    # A bend that leaves the plot area is as bad as one that crosses a box
    y_values = [y for _, y in positions.values()]
    if py.max() > max(y_values) + BOX_H / 2 + BEND_ROOM or py.min() < min(y_values) - BOX_H / 2 - BEND_ROOM:
        cost += 10
    return cost


def best_bend(source, target):
    return min(BEND_CANDIDATES, key=lambda r: (round(overlap_cost(source, target, r), 6), abs(r)))


# A column of more than three boxes packs its rows into the height of a three-box column, down to MIN_ROW_GAP
positions = {}
for level, members in enumerate(layers):
    gap = ROW_GAP if len(members) <= 3 else max(MIN_ROW_GAP, 2 * ROW_GAP / (len(members) - 1))
    for i, name in enumerate(members):
        if len(members) > 1:
            positions[name] = (level * LAYER_GAP, (len(members) - 1) / 2 * gap - i * gap)

# A box alone in its column takes the nearer of the two middle rows to the mean row of its neighbours in other columns
loners = [members[0] for members in layers if len(members) == 1]
mean_row = {}
for name in loners:
    neighbour_rows = [
        positions[other][1]
        for s, t in zip(df[SOURCE], df[TARGET], strict=True)
        for other in (s, t)
        if name in (s, t) and other != name and other in positions
    ]
    mean_row[name] = sum(neighbour_rows) / len(neighbour_rows) if neighbour_rows else 0
    positions[name] = (depth[name] * LAYER_GAP, ROW_GAP / 2 if mean_row[name] >= 0 else -ROW_GAP / 2)


# ...and moves to another row when that frees an edge that no bend frees from its lane
def total_cost():
    return sum(overlap_cost(s, t, best_bend(s, t)) for s, t in zip(df[SOURCE], df[TARGET], strict=True))


rows_offered = [k * ROW_GAP / 2 for k in range(-2, 3)]
for name in loners:
    x, lane = positions[name]
    costs = {}
    for y in rows_offered:
        positions[name] = (x, y)
        costs[y] = round(total_cost(), 6)
    best = min(rows_offered, key=lambda y: (costs[y], y != lane, abs(y - mean_row[name])))
    positions[name] = (x, best)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Nodes first, so each arrow can stop exactly at the border of its target box
circles = {}
for name in names:
    x, y = positions[name]
    circle = FancyBboxPatch(
        (x - BOX_W / 2, y - BOX_H / 2),
        BOX_W,
        BOX_H,
        boxstyle="round,pad=0,rounding_size=0.3",
        facecolor=group_colors[group_of[name]],
        edgecolor=INK_SOFT,
        linewidth=1.2,
        alpha=0.9,
        zorder=10,
    )
    ax.add_patch(circle)
    circles[name] = circle
    ax.text(
        *positions[name],
        name,
        ha="center",
        va="center",
        fontsize=8,
        fontweight="bold",
        color=label_ink(group_colors[group_of[name]]),
        zorder=11,
    )


arc_peaks = []
for source, target in zip(df[SOURCE], df[TARGET], strict=True):
    rad = best_bend(source, target)
    (x1, y1), (x2, y2) = positions[source], positions[target]
    arc_peaks.append((y1 + y2) / 2 - rad * (x2 - x1) / 2)
    arrow = FancyArrowPatch(
        positions[source],
        positions[target],
        arrowstyle="-|>",
        mutation_scale=11,
        color=INK_SOFT,
        linewidth=1.0,
        alpha=0.75,
        connectionstyle=f"arc3,rad={rad}",
        patchA=circles[source],
        patchB=circles[target],
        shrinkA=0,
        shrinkB=0,
        zorder=5,
    )
    ax.add_patch(arrow)

# Legend
legend_handles = [mpatches.Patch(color=color, label=group, alpha=0.9) for group, color in group_colors.items()]
leg = ax.legend(
    handles=legend_handles,
    loc="lower center",
    ncol=len(groups),
    fontsize=8,
    framealpha=0.95,
    title=SOURCE_GROUP,
    title_fontsize=9,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
for text in leg.get_texts():
    text.set_color(INK_SOFT)
leg.get_title().set_color(INK)

# Style
ax.set_title("network-directed · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ys = [y for _, y in positions.values()]
ax.set_xlim(-BOX_W, (n_layers - 1) * LAYER_GAP + BOX_W)
ax.set_ylim(min(ys + arc_peaks) - 1.45, max(ys + arc_peaks) + 0.3)
ax.set_aspect("equal")
ax.axis("off")

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
