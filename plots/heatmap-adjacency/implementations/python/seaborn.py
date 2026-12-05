""" anyplot.ai
heatmap-adjacency: Network Adjacency Matrix Heatmap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-05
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

# Imprint continuous ramp for filled cells (fields stops of the style guide)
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
SOURCE = "Source employee"  # role: source
TARGET = "Target employee"  # role: target
DEPARTMENT = "Source department"  # role: extra
WEIGHT = "Connection strength"  # role: weight

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
np.random.seed(42)

communities = {
    "Research": [
        "Lena Hoffmann",
        "Tom Becker",
        "Aiko Tanaka",
        "Marta Silva",
        "Jonas Keller",
        "Priya Nair",
        "Oskar Lund",
        "Elif Demir",
        "Carlos Ruiz",
    ],
    "Marketing": [
        "Sofia Rossi",
        "Daniel Moreau",
        "Hannah Weiss",
        "Ibrahim Yusuf",
        "Chloe Martin",
        "Viktor Novak",
        "Grace Okafor",
        "Luca Ferrari",
    ],
    "Engineering": [
        "Noah Fischer",
        "Mei Lin",
        "Samuel Adler",
        "Anna Kowalski",
        "Rafael Costa",
        "Yuki Sato",
        "Emma Larsen",
        "Omar Haddad",
    ],
}
dept_names = list(communities)
group_list = list(communities.values())
rows = []

# Within-department: dense, high-weight connections (undirected: both directions stored)
for dept, members in communities.items():
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if np.random.rand() < 0.78:
                w = np.random.uniform(0.5, 1.0)
                rows += [(members[i], dept, members[j], w), (members[j], dept, members[i], w)]

# Cross-department: sparse, low-weight connections
for gi in range(len(group_list)):
    for gj in range(gi + 1, len(group_list)):
        for u_name in group_list[gi]:
            for v_name in group_list[gj]:
                if np.random.rand() < 0.12:
                    w = np.random.uniform(0.08, 0.30)
                    rows += [(u_name, dept_names[gi], v_name, w), (v_name, dept_names[gj], u_name, w)]

df = pd.DataFrame(rows, columns=[SOURCE, DEPARTMENT, TARGET, WEIGHT])

# Plot: reads only df and the constants above
people = pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel())
adj = df.pivot_table(index=SOURCE, columns=TARGET, values=WEIGHT, aggfunc="max").reindex(index=people, columns=people)

# Reorder nodes by hierarchical clustering to expose block-diagonal structure
strength = adj.fillna(0).to_numpy()
dist = strength.max() - strength
np.fill_diagonal(dist, 0)
order = leaves_list(linkage(squareform(dist, checks=False), method="ward"))
adj_ordered = adj.iloc[order, order]

# Tick labels carry the person and their department
department = df.drop_duplicates(SOURCE).set_index(SOURCE)[DEPARTMENT]
tick_labels = [f"{name} ({str(department.get(name, '?'))[:3]})" for name in adj_ordered.index]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

sns.heatmap(
    adj_ordered,
    mask=adj_ordered.isna(),
    cmap=imprint_seq,
    vmin=0,
    vmax=max(1.0, np.nanmax(adj_ordered.to_numpy())),
    ax=ax,
    xticklabels=tick_labels,
    yticklabels=tick_labels,
    linewidths=0,
    square=True,
    cbar_kws={"label": WEIGHT, "shrink": 0.7, "pad": 0.02},
)

# Style colorbar
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(WEIGHT, fontsize=10, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)

# Labels and title
ax.set_xlabel(TARGET, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(SOURCE, fontsize=10, color=INK, labelpad=6)
ax.set_title("heatmap-adjacency · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)

ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="x", rotation=90)
ax.tick_params(axis="y", rotation=0)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
