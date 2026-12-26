"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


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
edges = [
    (index_of[s], index_of[t], w, dept_of[s] != dept_of[t])
    for s, t, w in zip(df[SOURCE], df[TARGET], df[WEIGHT], strict=True)
]
src_idx = np.array([e[0] for e in edges])
tgt_idx = np.array([e[1] for e in edges])

degrees = np.bincount(np.concatenate([src_idx, tgt_idx]), minlength=n)
departments = list(dict.fromkeys(dept_of[node] for node in node_ids))
dept_colors = {dept: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, dept in enumerate(departments)}

# Canvas — 3200×1800 px landscape (figsize=(8,4.5) × dpi=400); the legend sits right of the axes
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.03, right=0.80, top=0.91, bottom=0.09)
ax.set_facecolor(PAGE_BG)
ax.set_xlim(-1.08, 1.08)
ax.set_ylim(-1.08, 1.08)
ax.axis("off")

# Marker area (pt²) per node, the range seaborn maps the degree to
size_min, size_max = 50, 260
degree_span = max(degrees.max() - degrees.min(), 1)
areas = size_min + (degrees - degrees.min()) / degree_span * (size_max - size_min)
radius_px = np.sqrt(areas) / 2 * fig.dpi / 72

# Force-directed layout (Fruchterman-Reingold): the first start whose lines pass behind no foreign node
k = 0.5
iterations = 150
best_pos, best_clashes = None, None
for start in range(min(400, max(3, 20000 // len(edges)))):  # fewer starts on bigger tables
    rng = np.random.default_rng(start)
    pos = rng.random((n, 2)) * 2 - 1
    t = 1.0
    dt = t / (iterations + 1)
    for _ in range(iterations):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
        disp = (delta * (k * k / dist**2)[:, :, None]).sum(axis=1)
        pull = (pos[src_idx] - pos[tgt_idx]) * (
            np.maximum(np.linalg.norm(pos[src_idx] - pos[tgt_idx], axis=1), 0.01) / k
        )[:, None]
        np.subtract.at(disp, src_idx, pull)
        np.add.at(disp, tgt_idx, pull)
        step = np.maximum(np.linalg.norm(disp, axis=1), 0.01)
        pos += disp / step[:, None] * np.minimum(step, t)[:, None]
        t -= dt
    pos -= pos.mean(axis=0)
    pos /= np.maximum(np.abs(pos).max(axis=0), 1e-9)

    # Nudge nodes off lines they do not join (pixel space) until no line passes through a foreign node body
    px = ax.transData.transform(pos)
    rows_e = np.arange(len(edges))
    for _ in range(150):
        ab = px[tgt_idx] - px[src_idx]
        along = ((px[None, :, :] - px[src_idx][:, None, :]) * ab[:, None, :]).sum(axis=2) / np.maximum(
            (ab**2).sum(axis=1), 1e-9
        )[:, None]
        nearest = px[src_idx][:, None, :] + np.clip(along, 0, 1)[:, :, None] * ab[:, None, :]
        away = px[None, :, :] - nearest
        miss = np.linalg.norm(away, axis=2)
        miss[rows_e, src_idx] = np.inf
        miss[rows_e, tgt_idx] = np.inf
        hit = miss < radius_px[None, :] * 0.9
        clashes = int(hit.sum())
        if clashes == 0:
            break
        push = (away / np.maximum(miss, 1e-6)[:, :, None]) * hit[:, :, None] * 3
        px = px + push.sum(axis=0)
        inside = ax.transData.transform([(-1.04, -1.04), (1.04, 1.04)])
        px = np.clip(px, inside[0], inside[1])
    pos = ax.transData.inverted().transform(px)
    if best_clashes is None or clashes < best_clashes:
        best_pos, best_clashes = pos.copy(), clashes
    if clashes == 0:
        break
pos = best_pos

nodes = pd.DataFrame(
    {LAYOUT_X: pos[:, 0], LAYOUT_Y: pos[:, 1], DEPARTMENT: [dept_of[node] for node in node_ids], DEGREE: degrees}
)

# Edges: solid inside a department, dashed between departments, width = weight
for src, tgt, weight, between in edges:
    ax.plot(
        [pos[src, 0], pos[tgt, 0]],
        [pos[src, 1], pos[tgt, 1]],
        color=EDGE_COLOR,
        linewidth=0.5 + weight * 1.0,
        linestyle=(0, (3, 2)) if between else "-",
        alpha=0.30 if between else 0.22,
        zorder=1,
    )

# Nodes: hue = department, size = number of links; every person is a round node
sns.scatterplot(
    data=nodes,
    x=LAYOUT_X,
    y=LAYOUT_Y,
    hue=DEPARTMENT,
    hue_order=departments,
    palette=dept_colors,
    size=DEGREE,
    sizes=(size_min, size_max),
    alpha=0.95,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    legend=False,
    zorder=2,
)

# Names of the three best-connected people of each department, beside the node, page-colored around the letters
halo = [pe.withStroke(linewidth=2.5, foreground=PAGE_BG)]
labelled = [
    i for dept in departments for i in sorted(np.flatnonzero(nodes[DEPARTMENT] == dept), key=lambda i: -degrees[i])[:3]
]
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
centers = ax.transData.transform(pos)
placed = []
for node in labelled:
    text = ax.annotate(
        node_ids[node],
        pos[node],
        textcoords="offset points",
        xytext=(0, 0),
        fontsize=8,
        fontweight="bold",
        color=INK,
        path_effects=halo,
        zorder=4,
    )
    best = None
    for angle in (0, 180, 60, -60, 120, -120, 90, -90, 30, -30, 150, -150):
        ux, uy = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        gap = (radius_px[node] + 5) * 72 / fig.dpi
        text.xyann = (ux * gap, uy * gap)
        text.set_ha("left" if ux > 0.3 else "right" if ux < -0.3 else "center")
        text.set_va("bottom" if uy > 0.3 else "top" if uy < -0.3 else "center")
        box = text.get_window_extent(renderer)
        near_x = np.clip(centers[:, 0], box.x0, box.x1)
        near_y = np.clip(centers[:, 1], box.y0, box.y1)
        hits = np.hypot(centers[:, 0] - near_x, centers[:, 1] - near_y) < radius_px + 2
        hits[node] = False
        penalty = int(hits.sum()) * 10 + sum(box.overlaps(other) for other in placed) * 10
        penalty += 10 * int(box.x0 < ax.bbox.x0 or box.x1 > ax.bbox.x1 or box.y0 < ax.bbox.y0 or box.y1 > ax.bbox.y1)
        if best is None or penalty < best[0]:
            best = (penalty, text.xyann, text.get_ha(), text.get_va(), box)
        if penalty == 0:
            break
    text.xyann, ha, va = best[1], best[2], best[3]
    text.set_ha(ha)
    text.set_va(va)
    placed.append(text.get_window_extent(renderer))

# Legend beside the network: department with its head count
legend_handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="none",
        markersize=8,
        markerfacecolor=dept_colors[dept],
        markeredgecolor=PAGE_BG,
        label=f"{dept} ({(nodes[DEPARTMENT] == dept).sum()})",
    )
    for dept in departments
]
ax.legend(
    handles=legend_handles,
    loc="center left",
    bbox_to_anchor=(1.02, 0.5),
    fontsize=8,
    title=DEPARTMENT,
    title_fontsize=9,
    frameon=True,
    labelcolor=INK,
)

# Caption: what the lines and nodes stand for
caption = "Line = two people who work together · width = how closely · dashed = between departments · node size = number of links"
fig.text(0.5, 0.025, caption, fontsize=8, ha="center", va="bottom", color=INK_MUTED)

# Style
title = "network-force-directed · python · seaborn · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", y=0.965, color=INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
