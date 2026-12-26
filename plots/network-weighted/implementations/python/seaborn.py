"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator


# Theme tokens (prompts/default-style-guide.md "Background" and "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# Imprint palette, in canonical order: one color per position, first position on #009E73
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
EDGE_COLOR = INK_MUTED  # the muted anchor: edges sit behind the nodes and carry their weight in width alone

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
LAYOUT_STEPS = 300  # Fruchterman-Reingold iterations
LAYOUT_ASPECT = 1.45  # width over height of the layout box, the shape of the free canvas left of the legends
EDGE_CLEARANCE = 0.2  # layout units (the box is 2 high) a node keeps from edges it does not belong to
EDGE_PUSH = 50  # strength of the push that keeps that clearance
EDGE_WIDTHS = (0.6, 6.0)  # line width in points of the lightest and the heaviest edge
NODE_AREA = 700  # marker area in points² of the node with the largest total; area grows with the total

# Columns: set these to your table's column names
PLAYER_A = "Player A"  # role: source
PLAYER_B = "Player B"  # role: target
PASSES = "Passes"  # role: weight
POSITION_A = "Position A"  # role: source_group
POSITION_B = "Position B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("passes.csv")
GK, DEF, MID, ATT = "Goalkeeper", "Defense", "Midfield", "Attack"
df = pd.DataFrame(
    [
        ("Brandt", GK, "Kovac", DEF, 24),
        ("Brandt", GK, "Almeida", DEF, 30),
        ("Brandt", GK, "Sorensen", DEF, 14),
        ("Brandt", GK, "Okafor", DEF, 8),
        ("Kovac", DEF, "Almeida", DEF, 38),
        ("Kovac", DEF, "Lindqvist", MID, 22),
        ("Kovac", DEF, "Duarte", MID, 9),
        ("Almeida", DEF, "Sorensen", DEF, 36),
        ("Almeida", DEF, "Duarte", MID, 42),
        ("Sorensen", DEF, "Okafor", DEF, 33),
        ("Sorensen", DEF, "Marek", MID, 27),
        ("Okafor", DEF, "Haddad", MID, 20),
        ("Lindqvist", MID, "Duarte", MID, 31),
        ("Lindqvist", MID, "Marek", MID, 11),
        ("Lindqvist", MID, "Petrov", ATT, 18),
        ("Duarte", MID, "Marek", MID, 40),
        ("Duarte", MID, "Novak", ATT, 26),
        ("Duarte", MID, "Ferreira", ATT, 15),
        ("Marek", MID, "Haddad", MID, 29),
        ("Marek", MID, "Ferreira", ATT, 28),
        ("Marek", MID, "Tanaka", ATT, 19),
        ("Haddad", MID, "Tanaka", ATT, 24),
        ("Haddad", MID, "Rossi", ATT, 17),
        ("Petrov", ATT, "Novak", ATT, 21),
        ("Novak", ATT, "Ferreira", ATT, 13),
        ("Ferreira", ATT, "Tanaka", ATT, 10),
        ("Tanaka", ATT, "Rossi", ATT, 3),
    ],
    columns=[PLAYER_A, POSITION_A, PLAYER_B, POSITION_B, PASSES],
)

# Plot: reads only df and the constants above
edges = df.dropna(subset=[PASSES])
weights = edges[PASSES].to_numpy(dtype=float)

# Weighted degree: the summed weight of every edge that touches a node
edge_ends = pd.concat([edges.set_index(PLAYER_A)[PASSES], edges.set_index(PLAYER_B)[PASSES]])
totals = edge_ends.groupby(level=0, sort=False).sum()
names = totals.index
source = names.get_indexer(edges[PLAYER_A])
target = names.get_indexer(edges[PLAYER_B])

# Fruchterman-Reingold spring layout: heavier edges pull their ends harder together
n_nodes = len(names)
ideal = np.sqrt(4 * LAYOUT_ASPECT / n_nodes)
pull_factor = 1 + 4 * weights / weights.max()
foreign = (np.arange(n_nodes)[:, None] != source) & (np.arange(n_nodes)[:, None] != target)
angles = 2 * np.pi * np.arange(n_nodes) / n_nodes
pos = np.column_stack([LAYOUT_ASPECT * np.cos(angles), np.sin(angles)])
for step in range(LAYOUT_STEPS):
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
    disp = (delta * (ideal**2 / dist**2)[:, :, None]).sum(axis=1)
    edge_delta = pos[source] - pos[target]
    edge_dist = np.maximum(np.linalg.norm(edge_delta, axis=1), 0.01)
    pull = edge_delta * (edge_dist * pull_factor / ideal)[:, None]
    np.add.at(disp, source, -pull)
    np.add.at(disp, target, pull)
    if step >= 0.7 * LAYOUT_STEPS:
        # Once the springs have settled, push each node off the edges it does not belong to,
        # so no edge runs hidden beneath a node
        along = pos[:, None, :] - pos[source][None, :, :]
        share = np.clip((along * -edge_delta).sum(axis=2) / edge_dist**2, 0, 1)
        off_edge = along + share[:, :, None] * edge_delta
        off_dist = np.maximum(np.linalg.norm(off_edge, axis=2), 0.01)
        push = foreign * np.maximum(EDGE_CLEARANCE - off_dist, 0) * EDGE_PUSH / ideal
        disp += (off_edge / off_dist[:, :, None] * push[:, :, None]).sum(axis=1)
    length = np.maximum(np.linalg.norm(disp, axis=1), 0.01)
    pos += disp / length[:, None] * np.minimum(length, 0.1 * (1 - step / LAYOUT_STEPS))[:, None]
    pos = np.clip(pos, [-LAYOUT_ASPECT, -1], [LAYOUT_ASPECT, 1])

node_total = f"Total {PASSES[:1].lower()}{PASSES[1:]}"
POSITION = "Position"
positions = pd.concat([edges.set_index(PLAYER_A)[POSITION_A], edges.set_index(PLAYER_B)[POSITION_B]])
positions = positions.groupby(level=0, sort=False).first().reindex(names)
groups = list(dict.fromkeys(positions))
group_colors = dict(zip(groups, IMPRINT, strict=False))
nodes = pd.DataFrame({"x": pos[:, 0], "y": pos[:, 1], node_total: totals.to_numpy(), POSITION: positions.to_numpy()})
ends = np.column_stack([source, target]).ravel()
segments = pd.DataFrame(
    {"edge": np.repeat(np.arange(len(edges)), 2), "x": pos[ends, 0], "y": pos[ends, 1], PASSES: np.repeat(weights, 2)}
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.02, right=0.76, top=0.9, bottom=0.03)

# Edges: one line per edge, its width mapped from the weight by seaborn's size semantic
sns.lineplot(
    data=segments,
    x="x",
    y="y",
    units="edge",
    estimator=None,
    sort=False,
    size=PASSES,
    sizes=EDGE_WIDTHS,
    size_norm=(weights.min(), weights.max()),
    color=EDGE_COLOR,
    solid_capstyle="round",
    legend="brief",
    ax=ax,
)
edge_handles, edge_labels = ax.get_legend_handles_labels()

# Nodes: marker area proportional to the weighted degree, drawn above the edges
sns.scatterplot(
    data=nodes,
    x="x",
    y="y",
    size=node_total,
    sizes=(0, NODE_AREA),
    size_norm=(0, totals.max()),
    hue=POSITION,
    hue_order=groups,
    palette=group_colors,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    zorder=3,
    ax=ax,
)

# Legend entries: node colors by position, and gray circles for the total, drawn at the nodes' own area
position_handles = [
    Line2D([], [], ls="", marker="o", markersize=10, color=group_colors[g], markeredgecolor=PAGE_BG) for g in groups
]
levels = MaxNLocator(nbins=4).tick_values(0, totals.max())
levels = levels[(levels > 0) & (levels <= totals.max())]
total_handles = [
    Line2D([], [], ls="", marker="o", color=EDGE_COLOR, markersize=np.sqrt(NODE_AREA * level / totals.max()))
    for level in levels
]
total_labels = [f"{level:g}" for level in levels]

# Style: positions come from the layout, not from data, so no axes are drawn
pad_x = 0.16 * np.ptp(pos[:, 0])
pad_y = 0.2 * np.ptp(pos[:, 1])
ax.set_xlim(pos[:, 0].min() - pad_x, pos[:, 0].max() + pad_x)
ax.set_ylim(pos[:, 1].min() - pad_y, pos[:, 1].max() + pad_y)
ax.set_aspect("equal", adjustable="datalim")
ax.set_axis_off()
fig.canvas.draw()

# Labels: each one just outside its node, at the angle with the most room between the node's edges,
# taking the candidate whose text box covers the fewest edge points; a page-colored halo covers the rest
halo = [patheffects.withStroke(linewidth=2.5, foreground=PAGE_BG)]
radii = np.sqrt(NODE_AREA * totals.to_numpy() / totals.max()) / 2
renderer = fig.canvas.get_renderer()
free = ax.get_window_extent()  # the space left of the legends and below the title: a label must stay inside it
t = np.linspace(0, 1, 120)[:, None, None]
edge_px = ax.transData.transform((pos[source][None] * (1 - t) + pos[target][None] * t).reshape(-1, 2))
for i, name in enumerate(names):
    neighbors = np.concatenate([target[source == i], source[target == i]])
    offsets = pos[neighbors] - pos[i]
    edge_angles = np.arctan2(offsets[:, 1], offsets[:, 0])
    candidates = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    gap = np.abs(np.angle(np.exp(1j * (candidates[:, None] - edge_angles[None])))).min(axis=1)
    options = []
    for reach in (2, 8, 16):
        for label_angle, room in zip(candidates, gap, strict=True):
            dx, dy = np.cos(label_angle), np.sin(label_angle)
            text = ax.annotate(
                name,
                pos[i],
                xytext=((radii[i] + reach) * dx, (radii[i] + reach) * dy),
                textcoords="offset points",
                ha="left" if dx > 0.4 else "right" if dx < -0.4 else "center",
                va="bottom" if dy > 0.4 else "top" if dy < -0.4 else "center",
                fontsize=8,
                fontweight="bold",
                color=INK,
                path_effects=halo,
                zorder=4,
            )
            box = text.get_window_extent(renderer).padded(4)
            inside = (edge_px >= [box.x0, box.y0]).all(axis=1) & (edge_px <= [box.x1, box.y1]).all(axis=1)
            spill = box.x0 < free.x0 or box.x1 > free.x1 or box.y0 < free.y0 or box.y1 > free.y1
            text.remove()
            options.append((spill, inside.sum(), reach, -room, label_angle, reach))
    *_, label_angle, reach = min(options)
    dx, dy = np.cos(label_angle), np.sin(label_angle)
    ax.annotate(
        name,
        pos[i],
        xytext=((radii[i] + reach) * dx, (radii[i] + reach) * dy),
        textcoords="offset points",
        ha="left" if dx > 0.4 else "right" if dx < -0.4 else "center",
        va="bottom" if dy > 0.4 else "top" if dy < -0.4 else "center",
        fontsize=8,
        fontweight="bold",
        color=INK,
        path_effects=halo,
        zorder=4,
    )

# Legends: three separate boxes in the right column, each labeled with what it explains
legend_kws = {"fontsize": 9, "title_fontsize": 9, "frameon": True, "borderpad": 0.8}
largest = max(handle.get_markersize() for handle in total_handles)
legends = [
    ax.legend(
        position_handles,
        groups,
        title=POSITION,
        loc="upper left",
        bbox_to_anchor=(1.02, 1.0),
        labelspacing=0.4,
        **legend_kws,
    ),
    ax.legend(
        total_handles,
        total_labels,
        title=node_total,
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        handleheight=largest / legend_kws["fontsize"],
        handlelength=largest / legend_kws["fontsize"],
        labelspacing=0.4,
        **legend_kws,
    ),
    ax.legend(
        edge_handles,
        edge_labels,
        title=PASSES,
        loc="lower left",
        bbox_to_anchor=(1.02, 0.0),
        handlelength=3.2,
        labelspacing=0.35,
        **legend_kws,
    ),
]
for legend in legends[:-1]:
    ax.add_artist(legend)
for legend in legends:
    legend.get_title().set_color(INK)
    for text in legend.get_texts():
        text.set_color(INK_SOFT)

fig.suptitle(
    "Passes in One Match · network-weighted · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    color=INK,
    y=0.97,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
