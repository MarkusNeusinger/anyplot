"""anyplot.ai
heatmap-adjacency: Network Adjacency Matrix Heatmap
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-05-08
"""

import os
import sys


# Fix sys.path to avoid importing local seaborn.py / matplotlib.py instead of the libraries
if sys.path and sys.path[0] == os.path.dirname(__file__):
    sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (single series would use position 1)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

sns.set_theme(
    style="ticks",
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

# Columns: set these to your table's column names
SOURCE = "Source person"  # role: source
TARGET = "Target person"  # role: target
WEIGHT = "Connection strength"  # role: weight

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Corporate collaboration network: three departments, one row per undirected edge
np.random.seed(42)

communities = {
    "Research": ["Ana", "Ben", "Chloe", "Dev", "Elena", "Femi", "Gus", "Hana", "Ivo"],
    "Marketing": ["Jade", "Kofi", "Lena", "Marco", "Nia", "Omar", "Pia", "Quinn"],
    "Engineering": ["Rui", "Sara", "Tomas", "Uma", "Viktor", "Wen", "Xavi", "Yara"],
}
people = {name: f"{name} · {dept[:3]}" for dept, members in communities.items() for name in members}
edges = []

# Within-department: dense, high-weight connections
for members in communities.values():
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if np.random.rand() < 0.78:
                edges.append((people[members[i]], people[members[j]], np.random.uniform(0.5, 1.0)))

# Cross-department: sparse, low-weight connections
group_list = list(communities.values())
for gi in range(len(group_list)):
    for gj in range(gi + 1, len(group_list)):
        for u_name in group_list[gi]:
            for v_name in group_list[gj]:
                if np.random.rand() < 0.12:
                    edges.append((people[u_name], people[v_name], np.random.uniform(0.08, 0.30)))

df = pd.DataFrame(edges, columns=[SOURCE, TARGET, WEIGHT])

# Plot: reads only df and the constants above
nodes = pd.unique(pd.concat([df[SOURCE], df[TARGET]]))
adj = df.pivot_table(index=SOURCE, columns=TARGET, values=WEIGHT, aggfunc="max").reindex(index=nodes, columns=nodes)
# Undirected graph: mirror the edges so both triangles are filled; no edge means no cell
adj = np.fmax(adj.to_numpy(), adj.to_numpy().T)
adj = np.nan_to_num(adj, nan=0.0)

# Reorder nodes by hierarchical clustering to expose block-diagonal structure
top = adj.max()
dist = 1.0 - adj / top
np.fill_diagonal(dist, 0)
order = leaves_list(linkage(squareform(dist, checks=False), method="ward"))
adj_ordered = adj[np.ix_(order, order)]
nodes_ordered = list(nodes[order])

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

sns.heatmap(
    adj_ordered,
    mask=adj_ordered == 0,
    cmap=imprint_seq,
    vmin=0,
    vmax=top,
    ax=ax,
    xticklabels=nodes_ordered,
    yticklabels=nodes_ordered,
    linewidths=0,
    square=True,
    cbar_kws={"shrink": 0.75, "pad": 0.02},
)

# Style colorbar
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(WEIGHT, fontsize=10, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)

# Labels and title
ax.set_xlabel("Person (department)", fontsize=10, color=INK, labelpad=6)
ax.set_ylabel("Person (department)", fontsize=10, color=INK, labelpad=6)
ax.set_title("heatmap-adjacency · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)

ax.tick_params(axis="both", labelsize=6.5, colors=INK_SOFT)
ax.tick_params(axis="x", rotation=60)
ax.tick_params(axis="y", rotation=0)
for label in ax.get_xticklabels():
    label.set_horizontalalignment("right")
    label.set_rotation_mode("anchor")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
