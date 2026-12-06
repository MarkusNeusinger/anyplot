""" anyplot.ai
network-directed: Directed Network Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import patheffects
from matplotlib.colors import to_rgb
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
from matplotlib.textpath import TextPath


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per node group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
LAYOUT_STEPS = 500  # force-directed iterations; the layout settles well before this
LAYOUT_STARTS = 8  # starting arrangements tried; the cleanest result is drawn
GOLDEN_ANGLE = np.pi * (3 - np.sqrt(5))  # turn between neighbouring nodes of the sunflower start
MAX_RADIUS_PT = 24  # node radius when the layout leaves room for it
LABEL_PT = 9  # node label size when the label fits its node
LABEL_MIN_PT = 6.5  # smallest label size; a longer name runs past its node on a halo of the node's color


def luminance(color):
    """WCAG relative luminance of a color."""
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Columns: set these to your table's column names
SOURCE = "Module"  # role: source
TARGET = "Imported module"  # role: target
WEIGHT = "Import weight"  # role: weight
SOURCE_GROUP = "Layer"  # role: source_group
TARGET_GROUP = "Imported layer"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("imports.csv")
# Software module dependencies: each row is one import, pointing from the importing module to the imported one
layer = {
    "app": "Core",
    "config": "Core",
    "api": "Services",
    "auth": "Services",
    "router": "Services",
    "mware": "Services",
    "db": "Data",
    "cache": "Data",
    "model": "Data",
    "log": "Utils",
    "valid": "Utils",
}
df = pd.DataFrame(
    [
        ("app", "config", 3),
        ("app", "db", 5),
        ("app", "api", 5),
        ("app", "auth", 4),
        ("api", "valid", 4),
        ("api", "router", 3),
        ("api", "log", 2),
        ("auth", "cache", 4),
        ("auth", "db", 3),
        ("auth", "log", 2),
        ("db", "config", 3),
        ("db", "log", 1),
        ("cache", "config", 2),
        ("router", "valid", 3),
        ("router", "mware", 2),
        ("model", "db", 4),
        ("model", "valid", 3),
        ("mware", "auth", 3),
        ("mware", "log", 1),
    ],
    columns=[SOURCE, TARGET, WEIGHT],
)
df[SOURCE_GROUP] = df[SOURCE].map(layer)
df[TARGET_GROUP] = df[TARGET].map(layer)

# Plot: reads only df and the constants above
edges = df.dropna(subset=[SOURCE, TARGET])

# Nodes: the distinct sources and targets in the order the edge list meets them, each with its group
ends = pd.DataFrame(
    {
        "node": np.column_stack([edges[SOURCE], edges[TARGET]]).ravel(),
        "group": np.column_stack([edges[SOURCE_GROUP], edges[TARGET_GROUP]]).ravel(),
    }
)
nodes = ends.dropna(subset=["group"]).drop_duplicates("node").set_index("node")["group"]
names = list(dict.fromkeys(ends["node"]))
groups = list(dict.fromkeys(nodes))
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(groups)}
node_colors = [group_colors.get(nodes.get(name), INK_SOFT) for name in names]

# Edge width: one rule for every edge, growing linearly with the weight
w_min, w_max = edges[WEIGHT].min(), edges[WEIGHT].max()
w_span = w_max - w_min if w_max > w_min else 1


def edge_width(weight):
    """Line width from 1.05 pt at the lightest edge to 2.45 pt at the heaviest."""
    return 1.05 + 1.4 * (weight - w_min) / w_span


fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Legend in a column on the right: node groups, then the lightest and heaviest edge; the graph gets the rest
legend_handles = [
    Line2D([0], [0], marker="o", linestyle="", markersize=8, markerfacecolor=c, markeredgecolor=PAGE_BG, label=g)
    for g, c in group_colors.items()
]
legend_handles += [
    Line2D([0], [0], color=INK_SOFT, alpha=0.7, linewidth=edge_width(w), label=f"{WEIGHT} {w}") for w in (w_min, w_max)
]
legend = fig.legend(
    handles=legend_handles,
    loc="center right",
    bbox_to_anchor=(0.99, 0.5),
    fontsize=8,
    title=SOURCE_GROUP,
    title_fontsize=9,
    alignment="left",
    frameon=False,
    labelcolor=INK,
)
fig.canvas.draw()
legend_share = legend.get_window_extent().width / fig.bbox.width + 0.02
fig.subplots_adjust(left=0.01, right=0.99 - legend_share, bottom=0.02, top=0.91)

# Node size from the room each node gets in the drawing box (in points); labels shrink only to fit their node
box = fig.get_size_inches() * 72 * [ax.get_position().width, ax.get_position().height]
n_nodes = len(names)
k = np.sqrt(box.prod() / n_nodes)  # ideal distance between neighbouring nodes
radius_pt = min(MAX_RADIUS_PT, 0.25 * k)
bold = FontProperties(weight="bold")
widest = max(TextPath((0, 0), str(name), size=LABEL_PT, prop=bold).get_extents().width for name in names)
label_pt = max(LABEL_MIN_PT, min(LABEL_PT, LABEL_PT * (2 * radius_pt - 6) / widest))

# Layout: force-directed (Fruchterman-Reingold) inside the box, in points, from several deterministic starts;
# the start whose edges keep farthest from the nodes they do not join wins
index = {name: i for i, name in enumerate(names)}
src = edges[SOURCE].map(index).to_numpy()
dst = edges[TARGET].map(index).to_numpy()
unjoined = (np.arange(n_nodes)[:, None] != src) & (np.arange(n_nodes)[:, None] != dst)  # node i not on edge e
low, high = radius_pt + 2, box - radius_pt - 2
best_clearance = -np.inf
for start in range(LAYOUT_STARTS):
    # Start: the nodes on a sunflower spiral filling the box, in an order and a turn of their own for each start
    slot = np.argsort(np.argsort((np.arange(n_nodes) * (start + 1) * GOLDEN_ANGLE / (2 * np.pi)) % 1))
    angle = slot * GOLDEN_ANGLE + 2 * np.pi * start / LAYOUT_STARTS
    spiral = np.sqrt((slot + 0.5) / n_nodes)[:, None] * np.column_stack([np.cos(angle), np.sin(angle)])
    pos = (low + high) / 2 + (high - low) / 2 * spiral
    for step in range(LAYOUT_STEPS + 1):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 1)
        force = (delta * ((k / dist) ** 2)[..., None]).sum(axis=1)  # every pair of nodes repels
        along = pos[dst] - pos[src]
        pull = along * np.linalg.norm(along, axis=1, keepdims=True) / k  # every edge pulls its two nodes together
        np.add.at(force, src, pull)
        np.add.at(force, dst, -pull)
        # An edge passing within three radii of a node it does not join pushes that node off and moves away itself
        share = np.clip(((pos[:, None] - pos[src]) * along).sum(axis=2) / np.maximum((along**2).sum(axis=1), 1), 0, 1)
        away = pos[:, None, :] - (pos[src] + share[..., None] * along)
        gap = np.maximum(np.linalg.norm(away, axis=2), 1)
        push = away * (unjoined * np.maximum(3 * radius_pt - gap, 0) * 3 * k / gap**2)[..., None]
        force += push.sum(axis=1)
        np.add.at(force, src, -(push * (1 - share)[..., None]).sum(axis=0))
        np.add.at(force, dst, -(push * share[..., None]).sum(axis=0))
        size = np.maximum(np.linalg.norm(force, axis=1, keepdims=True), 1e-9)
        cooling = 0.1 * box[0] * (1 - step / LAYOUT_STEPS)  # zero in the last pass, which only measures the gaps
        pos = np.clip(pos + force / size * np.minimum(size, cooling), low, high)
    clearance = np.where(unjoined, gap, np.inf).min() if unjoined.any() else 0
    if clearance > best_clearance:
        best_clearance, best_pos = clearance, pos
pos = best_pos
ax.set_xlim(0, box[0])
ax.set_ylim(0, box[1])

# Edges: straight, with filled arrowheads stopping at the border of the target node
pairs = set(zip(src, dst, strict=True))
for s, t, weight in zip(src, dst, edges[WEIGHT], strict=True):
    ax.add_patch(
        FancyArrowPatch(
            tuple(pos[s]),
            tuple(pos[t]),
            connectionstyle=f"arc3,rad={0.15 if (t, s) in pairs else 0}",  # only a two-way pair bends apart
            arrowstyle="-|>",
            mutation_scale=0.5 * radius_pt,  # arrowheads in proportion to the nodes
            shrinkA=radius_pt + 1,
            shrinkB=radius_pt + 2,
            color=INK_SOFT,
            alpha=0.7,
            linewidth=edge_width(weight),
            zorder=1,
        )
    )

# Nodes, each labeled with its name in the ink (dark or light) that has the higher contrast on its fill
sns.scatterplot(
    x=pos[:, 0],
    y=pos[:, 1],
    hue=names,
    palette=dict(zip(names, node_colors, strict=True)),
    s=(2 * radius_pt) ** 2,  # marker size is the square of the circle's diameter in points
    edgecolor=PAGE_BG,
    linewidth=1.5,
    legend=False,
    ax=ax,
    zorder=2,
)
dark, light = "#1A1A17", "#FAF8F1"
for name, (x, y), fill in zip(names, pos, node_colors, strict=True):
    lum = luminance(fill)
    on_dark = (luminance(light) + 0.05) / (lum + 0.05) > (lum + 0.05) / (luminance(dark) + 0.05)
    ax.text(
        x,
        y,
        name,
        ha="center",
        va="center",
        fontsize=label_pt,
        fontweight="bold",
        color=light if on_dark else dark,
        path_effects=[patheffects.withStroke(linewidth=2.5, foreground=fill)],
        zorder=3,
    )

# Style
ax.set_title("network-directed · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.axis("off")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
