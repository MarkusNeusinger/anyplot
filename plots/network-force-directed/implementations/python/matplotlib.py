"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os
import pathlib

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection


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

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source team"  # role: source_group
TARGET_GROUP = "Target team"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# 50-person company friendship network with 3 departments: dense inside a team, a few bridges between teams
np.random.seed(42)
teams = {"Engineering": range(0, 18), "Marketing": range(18, 35), "Sales": range(35, 50)}
team_of = {person: team for team, members in teams.items() for person in members}
edges = []
for members in teams.values():
    for i in members:
        for j in range(i + 1, members.stop):
            if np.random.random() < 0.3:
                edges.append((i, j))
edges += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
df = pd.DataFrame(
    {
        SOURCE: [f"Person {i + 1:02d}" for i, _ in edges],
        TARGET: [f"Person {j + 1:02d}" for _, j in edges],
        SOURCE_GROUP: [team_of[i] for i, _ in edges],
        TARGET_GROUP: [team_of[j] for _, j in edges],
    }
)

# Plot: reads only df and the constants above
df = df.dropna()
nodes = sorted(set(df[SOURCE]) | set(df[TARGET]))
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
degree = np.bincount(np.concatenate([src, tgt]), minlength=len(nodes))

# Force-directed layout (Fruchterman-Reingold, 200 iterations)
n = len(nodes)
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5
for iteration in range(200):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
    for a, b in zip(src, tgt, strict=True):
        diff = positions[a] - positions[b]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive_force = (dist * dist / k) * (diff / dist)
        displacement[a] -= attractive_force
        displacement[b] += attractive_force
    temperature = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.15 * temperature)

pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.96 + 0.02

# Canvas: 3200×1800 px (landscape 16:9)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Edges: one width for all, bridges set apart by dash and tone only
segments = np.stack([positions[src], positions[tgt]], axis=1)
ax.add_collection(LineCollection(segments[~is_bridge], colors=INK_SOFT, linewidths=0.7, alpha=0.22, zorder=1))
ax.add_collection(
    LineCollection(segments[is_bridge], colors=INK_MUTED, linewidths=0.7, alpha=0.8, linestyle="dashed", zorder=1)
)

# Nodes sized by degree, colored by team
node_sizes = 80 + degree * 12
node_colors = [group_color[group_of[name]] for name in nodes]
ax.scatter(
    positions[:, 0],
    positions[:, 1],
    s=node_sizes,
    c=node_colors,
    edgecolors=PAGE_BG,
    linewidths=1.2,
    alpha=0.92,
    zorder=2,
)

# Label the top 2 hubs per team, on the side of the node with the most free room
members_by_group = {g: [i for i, name in enumerate(nodes) if group_of[name] == g] for g in groups}
directions = [(np.cos(a), np.sin(a)) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
for g, members in members_by_group.items():
    for hub in sorted(members, key=lambda m: degree[m], reverse=True)[:2]:
        others = np.delete(positions, hub, axis=0)
        reach = np.array([0.012, 0.022]) * (1 + node_sizes[hub] / 400)
        best = max(
            directions,
            key=lambda d: np.linalg.norm(others - (positions[hub] + 3.5 * reach * np.array(d)), axis=1).min(),
        )
        x, y = positions[hub] + reach * np.array(best)
        ha = "left" if best[0] > 0.35 else "right" if best[0] < -0.35 else "center"
        va = "bottom" if best[1] > 0.35 else "top" if best[1] < -0.35 else "center"
        ax.text(
            x,
            y,
            f"Hub ({g[0]})",
            fontsize=8,
            fontweight="bold",
            ha=ha,
            va=va,
            color=INK,
            zorder=4,
            path_effects=[patheffects.withStroke(linewidth=2.5, foreground=PAGE_BG)],
        )

title = "network-force-directed · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.02, 1.02)
ax.axis("off")

legend_handles = [
    ax.scatter([], [], c=group_color[g], s=80, edgecolors=PAGE_BG, linewidths=1.2, label=g) for g in groups
]
leg = ax.legend(
    handles=legend_handles,
    loc="lower right",
    fontsize=8,
    title="Teams",
    title_fontsize=10,
    framealpha=0.95,
    fancybox=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.text(
    0.5,
    0.01,
    f"{n} nodes · {len(df)} edges · node size ∝ degree · dashed = cross-team bridges",
    ha="center",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
)

fig.subplots_adjust(left=0.03, right=0.97, top=0.93, bottom=0.07)
plt.savefig(OUTPUT_DIR / f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
