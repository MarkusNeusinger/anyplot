""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
EDGE_COLOR = "#4A4A44" if THEME == "light" else "#B8B7B0"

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

# Imprint categorical palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your edge list's column names
SOURCE = "Source node"  # role: source
TARGET = "Target node"  # role: target
WEIGHT = "Edge weight"  # role: weight
SOURCE_DEPT = "Source department"  # role: source_group
TARGET_DEPT = "Target department"  # role: target_group

# Columns of the node table derived below the Data block (also the legend title)
LAYOUT_X = "Layout x"  # role: extra
LAYOUT_Y = "Layout y"  # role: extra
DEPARTMENT = "Department"  # role: extra
DEGREE = "Degree"  # role: extra
NODE_TYPE = "Node type"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# Organizational social network: 3 departments, stochastic block model
np.random.seed(42)
community_sizes = [15, 12, 10]
community_names = ["Engineering", "Marketing", "Sales"]
communities = []
for comm_idx, size in enumerate(community_sizes):
    communities.extend([comm_idx] * size)

people = [
    "Ana", "Ben", "Chloe", "Dev", "Elif", "Finn", "Grace", "Hugo", "Iris", "Jon", "Kira", "Liam", "Mia", "Noah", "Omar",
    "Pia", "Quinn", "Ravi", "Sara", "Tom", "Uma", "Vik", "Wen", "Xena", "Yara", "Zoe", "Alba", "Bram", "Cleo", "Dara",
    "Eli", "Faye", "Gus", "Hana", "Ivan", "Jade", "Kai",
]  # fmt: skip
rows = []
for i in range(len(communities)):
    for j in range(i + 1, len(communities)):
        if communities[i] == communities[j]:
            if np.random.random() < 0.35:
                rows.append((people[i], people[j], np.random.uniform(0.5, 1.0)))
        else:
            if np.random.random() < 0.05:
                rows.append((people[i], people[j], np.random.uniform(0.3, 0.7)))
df = pd.DataFrame(
    {
        SOURCE: [r[0] for r in rows],
        TARGET: [r[1] for r in rows],
        WEIGHT: [r[2] for r in rows],
        SOURCE_DEPT: [community_names[communities[people.index(r[0])]] for r in rows],
        TARGET_DEPT: [community_names[communities[people.index(r[1])]] for r in rows],
    }
)

# Plot: node table from the edge list
node_ids = list(dict.fromkeys(node for pair in zip(df[SOURCE], df[TARGET], strict=True) for node in pair))
index_of = {node: i for i, node in enumerate(node_ids)}
n = len(node_ids)
dept_of = {**dict(zip(df[SOURCE], df[SOURCE_DEPT], strict=True)), **dict(zip(df[TARGET], df[TARGET_DEPT], strict=True))}
edges = [(index_of[s], index_of[t], w) for s, t, w in zip(df[SOURCE], df[TARGET], df[WEIGHT], strict=True)]

degrees = [0] * n
bridge_nodes = set()
for (src, tgt, _), dept_s, dept_t in zip(edges, df[SOURCE_DEPT], df[TARGET_DEPT], strict=True):
    degrees[src] += 1
    degrees[tgt] += 1
    if dept_s != dept_t:
        bridge_nodes.update((src, tgt))

# Force-directed layout (Fruchterman-Reingold inline)
k = 0.5
iterations = 150
pos = np.random.rand(n, 2) * 2 - 1
t = 1.0
dt = t / (iterations + 1)

for _ in range(iterations):
    disp = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            delta = pos[i] - pos[j]
            dist = max(np.linalg.norm(delta), 0.01)
            force = (k * k) / dist
            force_vec = (delta / dist) * force
            disp[i] += force_vec
            disp[j] -= force_vec
    for src, tgt, _ in edges:
        delta = pos[src] - pos[tgt]
        dist = max(np.linalg.norm(delta), 0.01)
        force = (dist * dist) / k
        force_vec = (delta / dist) * force
        disp[src] -= force_vec
        disp[tgt] += force_vec
    for i in range(n):
        disp_norm = max(np.linalg.norm(disp[i]), 0.01)
        pos[i] += (disp[i] / disp_norm) * min(disp_norm, t)
    t -= dt

# Normalize positions to [-1, 1]
pos -= pos.mean(axis=0)
max_coord = np.abs(pos).max()
if max_coord > 0:
    pos /= max_coord

# Node table for seaborn three-way encoding (hue + size + style)
nodes = pd.DataFrame(
    {
        LAYOUT_X: pos[:, 0],
        LAYOUT_Y: pos[:, 1],
        DEPARTMENT: [dept_of[node] for node in node_ids],
        DEGREE: degrees,
        NODE_TYPE: ["Bridge" if i in bridge_nodes else "Member" for i in range(n)],
    }
)
departments = list(pd.unique(nodes[DEPARTMENT]))
dept_colors = {dept: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, dept in enumerate(departments)}

# Canvas — 3200×1800 px landscape (figsize=(8,4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Edges
for src, tgt, weight in edges:
    ax.plot(
        [pos[src, 0], pos[tgt, 0]],
        [pos[src, 1], pos[tgt, 1]],
        color=EDGE_COLOR,
        linewidth=0.5 + weight * 1.0,
        alpha=0.22,
        zorder=1,
    )

# Nodes via seaborn three-way encoding: hue=department, size=degree, style=node_type
# Diamond markers distinguish bridge nodes (cross-community connectors) from regular members
sns.scatterplot(
    data=nodes,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    hue=DEPARTMENT,
    hue_order=departments,
    palette=dept_colors,
    size=DEGREE,
    sizes=(80, 400),
    style=NODE_TYPE,
    style_order=["Member", "Bridge"],
    markers={"Member": "o", "Bridge": "D"},
    alpha=0.90,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    legend=False,
    zorder=2,
)

# Label top 4 hubs by degree only — prevents center-cluster label overlap
top_hubs = sorted(range(n), key=lambda i: degrees[i], reverse=True)[:4]
for node in top_hubs:
    ax.annotate(
        node_ids[node],
        (pos[node, 0], pos[node, 1]),
        fontsize=8,
        ha="center",
        va="bottom",
        xytext=(0, 7),
        textcoords="offset points",
        fontweight="bold",
        color=INK_SOFT,
    )

# Legend — departments (circle) + bridge node indicator (diamond)
legend_elements = []
for dept in departments:
    legend_elements.append(
        plt.scatter(
            [],
            [],
            c=dept_colors[dept],
            s=80,
            marker="o",
            label=f"{dept} ({(nodes[DEPARTMENT] == dept).sum()})",
            edgecolor=PAGE_BG,
            linewidth=0.8,
        )
    )
legend_elements.append(
    plt.scatter([], [], c=INK_SOFT, s=80, marker="D", edgecolor=PAGE_BG, linewidth=0.8, label="Bridge node")
)

ax.legend(
    handles=legend_elements,
    loc="upper left",
    fontsize=8,
    title=DEPARTMENT,
    title_fontsize=9,
    frameon=True,
    labelcolor=INK,
)

# Network summary below the plot (bottom centre)
avg_degree = sum(degrees) / n
stats_text = f"Marker size = degree  ·  Nodes: {n}  ·  Edges: {len(edges)}  ·  Avg degree: {avg_degree:.1f}  ·  Bridges: {len(bridge_nodes)}"
fig.text(0.5, 0.025, stats_text, fontsize=8, ha="center", va="bottom", color=INK_MUTED)

# Style
title = "network-force-directed · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=10, color=INK)
ax.axis("off")

plt.subplots_adjust(left=0.07, right=0.97, top=0.91, bottom=0.08)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
