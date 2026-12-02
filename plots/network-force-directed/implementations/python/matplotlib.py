"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
"""

import os
import pathlib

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

# Imprint palette: all eight positions in canonical order, first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your edge list's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
SOURCE_TEAM = "Source team"  # role: extra
TARGET_TEAM = "Target team"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# 50-person company social network with 3 departments; one row per friendship
np.random.seed(42)
team_names = ["Engineering", "Marketing", "Sales"]
team_ranges = [(0, 18), (18, 35), (35, 50)]
team_of = {i: team_names[t] for t, (start, stop) in enumerate(team_ranges) for i in range(start, stop)}

edge_pairs = []
for start, stop in team_ranges:
    for i in range(start, stop):
        for j in range(i + 1, stop):
            if np.random.random() < 0.3:
                edge_pairs.append((i, j))
# Sparse cross-department bridge edges
edge_pairs += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]

df = pd.DataFrame(
    {
        SOURCE: [s for s, _ in edge_pairs],
        TARGET: [t for _, t in edge_pairs],
        SOURCE_TEAM: [team_of[s] for s, _ in edge_pairs],
        TARGET_TEAM: [team_of[t] for _, t in edge_pairs],
    }
)

# Plot: reads only df and the constants above
node_ids = sorted(set(df[SOURCE]) | set(df[TARGET]))
node_index = {nid: i for i, nid in enumerate(node_ids)}
node_team = {
    **dict(zip(df[SOURCE], df[SOURCE_TEAM], strict=False)),
    **dict(zip(df[TARGET], df[TARGET_TEAM], strict=False)),
}
teams = list(dict.fromkeys(node_team[nid] for nid in node_ids))
team_color = {team: IMPRINT_PALETTE[i] for i, team in enumerate(teams)}
src_idx = df[SOURCE].map(node_index).to_numpy()
tgt_idx = df[TARGET].map(node_index).to_numpy()
is_bridge = (df[SOURCE_TEAM] != df[TARGET_TEAM]).to_numpy()

# Force-directed layout (Fruchterman-Reingold)
n = len(node_ids)
n_iter = 200
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5

for iteration in range(n_iter):
    displacement = np.zeros((n, 2))

    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            repulsive_force = (k * k / dist) * (diff / dist)
            displacement[i] += repulsive_force
            displacement[j] -= repulsive_force

    for src, tgt in zip(src_idx, tgt_idx, strict=True):
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive_force = (dist * dist / k) * (diff / dist)
        displacement[src] -= attractive_force
        displacement[tgt] += attractive_force

    temperature = 1 - iteration / n_iter
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.15 * temperature)

pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.84 + 0.08

degrees = np.bincount(np.concatenate([src_idx, tgt_idx]), minlength=n)
node_sizes = 80 + degrees * 12
node_colors = [team_color[node_team[nid]] for nid in node_ids]

# Canvas: 3200×1800 px (landscape 16:9)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Intra-community edges (solid, subtle — dense within-team connections)
intra_lines = [(positions[s], positions[t]) for s, t in zip(src_idx[~is_bridge], tgt_idx[~is_bridge], strict=True)]
ax.add_collection(LineCollection(intra_lines, colors=INK_SOFT, linewidths=0.7, alpha=0.22, zorder=1))

# Bridge edges (dashed, more visible — sparse cross-team connections reveal structure)
bridge_lines = [(positions[s], positions[t]) for s, t in zip(src_idx[is_bridge], tgt_idx[is_bridge], strict=True)]
ax.add_collection(
    LineCollection(bridge_lines, colors=INK_MUTED, linewidths=1.2, alpha=0.65, linestyle="dashed", zorder=1)
)

# Nodes sized by degree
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

# Label top 2 hubs per community
for team in teams:
    members = [i for i, nid in enumerate(node_ids) if node_team[nid] == team]
    for i in sorted(members, key=lambda m: degrees[m], reverse=True)[:2]:
        x, y = positions[i]
        offset = 0.008 + 0.0007 * np.sqrt(node_sizes[i])
        ax.text(
            x,
            y + offset,
            f"Hub ({team[0]})",
            fontsize=8,
            fontweight="bold",
            ha="center",
            va="bottom",
            color=INK,
            zorder=4,
            bbox={"facecolor": ELEVATED_BG, "edgecolor": "none", "boxstyle": "round,pad=0.2", "alpha": 0.85},
        )

title = "network-force-directed · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.02, 1.02)
ax.axis("off")

legend_handles = [
    ax.scatter([], [], c=team_color[team], s=80, edgecolors=PAGE_BG, linewidths=1.2, label=team) for team in teams
]
leg = ax.legend(
    handles=legend_handles,
    loc="upper left",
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
