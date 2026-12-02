"""anyplot.ai
network-basic: Basic Network Graph
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per department in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PERSON = "Person"  # role: nodes
DEPARTMENT = "Department"  # role: extra
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra

# Data: replace this block with your own tables, for example df = pd.read_csv("edges.csv")
# df is the edge list (one row per friendship); nodes holds each person's department
nodes = pd.DataFrame(
    {
        PERSON: [
            *["Alice", "Bob", "Carol", "David", "Eve"],
            *["Frank", "Grace", "Henry", "Ivy", "Jack"],
            *["Kate", "Leo", "Mia", "Noah", "Olivia"],
            *["Paul", "Quinn", "Ryan", "Sara", "Tom"],
        ],
        DEPARTMENT: ["Engineering"] * 5 + ["Research"] * 5 + ["Marketing"] * 5 + ["Design"] * 5,
    }
)
friendships = [
    # Engineering internal
    ("Alice", "Bob"),
    ("Alice", "Carol"),
    ("Bob", "Carol"),
    ("Bob", "David"),
    ("Carol", "Eve"),
    ("David", "Eve"),
    # Research internal
    ("Frank", "Grace"),
    ("Frank", "Henry"),
    ("Grace", "Ivy"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Ivy", "Jack"),
    # Marketing internal
    ("Kate", "Leo"),
    ("Kate", "Mia"),
    ("Leo", "Noah"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Noah", "Olivia"),
    # Design internal
    ("Paul", "Quinn"),
    ("Paul", "Ryan"),
    ("Quinn", "Sara"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    # Cross-department
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(friendships, columns=[SOURCE, TARGET])

# Plot: reads only df, nodes and the constants above
people = list(nodes[PERSON])
departments = list(nodes[DEPARTMENT].unique())
member_of = dict(zip(nodes[PERSON], nodes[DEPARTMENT], strict=True))
degree = pd.concat([df[SOURCE], df[TARGET]]).value_counts()

# Marker area (points^2) grows with degree; its radius in inches feeds the layout
sizes = {person: 1000 + 200 * degree.get(person, 0) for person in people}
radius_in = {person: np.sqrt(sizes[person]) / 2 / 72 for person in people}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.82, bottom=0.02)
ax.set_facecolor(PAGE_BG)

# One data unit is one inch, so marker radii and node distances share a scale
fig_w, fig_h = fig.get_size_inches()
half_w = fig_w * 0.96 / 2
half_h = fig_h * 0.80 / 2

# Force-directed layout (Fruchterman-Reingold style, no networkx), one department at a time:
# the department blocks sit in a grid, and bridges are drawn afterwards without bending them.
# A final pass keeps every pair of markers apart by the sum of their rendered radii.
rng = np.random.default_rng(42)
K_LOCAL = 1.0
columns = int(np.ceil(np.sqrt(len(departments))))
rows = int(np.ceil(len(departments) / columns))
pos = {}
for g, department in enumerate(departments):
    members = [person for person in people if member_of[person] == department]
    m = len(members)
    idx = {person: i for i, person in enumerate(members)}
    local_edges = [(idx[s], idx[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True) if s in idx and t in idx]
    angle = 2 * np.pi * np.arange(m) / m
    local = np.column_stack([np.cos(angle), np.sin(angle)]) * K_LOCAL + rng.normal(0, 0.05, (m, 2))

    for step in range(200):
        move = np.zeros((m, 2))
        for i in range(m):
            for j in range(i + 1, m):
                diff = local[i] - local[j]
                dist = max(np.linalg.norm(diff), 0.01)
                force = (K_LOCAL**2 / dist) * (diff / dist)
                move[i] += force
                move[j] -= force
        for i, j in local_edges:
            diff = local[i] - local[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (dist**2 / K_LOCAL) * (diff / dist)
            move[i] -= force
            move[j] += force
        length = np.linalg.norm(move, axis=1, keepdims=True)
        local += move / np.maximum(length, 1e-9) * np.minimum(length, 0.08 * (1 - step / 200))

    local[:, 1] *= 0.4  # flatten the block to fit its quadrant
    for _ in range(300):  # marker-aware separation
        for i in range(m):
            for j in range(i + 1, m):
                diff = local[i] - local[j]
                dist = max(np.linalg.norm(diff), 1e-6)
                need = (radius_in[members[i]] + radius_in[members[j]]) * 1.12
                if dist < need:
                    shift = (need - dist) / 2 * diff / dist
                    local[i] += shift
                    local[j] -= shift

    local -= (local.min(axis=0) + local.max(axis=0)) / 2
    cell_center = np.array([(g % columns - (columns - 1) / 2) * half_w, ((rows - 1) / 2 - g // columns) * half_h])
    for person, i in idx.items():
        pos[person] = cell_center + local[i]

# Edges stay thinner and lighter than the nodes
for s, t in zip(df[SOURCE], df[TARGET], strict=True):
    ax.add_patch(
        FancyArrowPatch(
            tuple(pos[s]),
            tuple(pos[t]),
            connectionstyle="arc3,rad=0.15",
            arrowstyle="-",
            color=INK_SOFT,
            linewidth=1.4,
            alpha=0.5,
            zorder=1,
        )
    )

# Nodes: size by degree, color by department, label inside
for person in people:
    x, y = pos[person]
    color = IMPRINT_PALETTE[departments.index(member_of[person])]
    ax.scatter(x, y, s=sizes[person], c=color, edgecolors=PAGE_BG, linewidths=2.5, zorder=2)
    ax.text(x, y, person, fontsize=9, fontweight="bold", ha="center", va="center", color=INK, zorder=3)

# Style
title = "Social Network · network-basic · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, y=0.97)
ax.set_xlim(-half_w, half_w)
ax.set_ylim(-half_h, half_h)
ax.set_aspect("equal")
ax.axis("off")

# Legend in the reserved top margin, clear of the network
legend_handles = [
    ax.scatter([], [], c=IMPRINT_PALETTE[i], s=350, edgecolors=PAGE_BG, linewidths=2, label=name)
    for i, name in enumerate(departments)
]
leg = fig.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.935),
    ncol=len(departments),
    fontsize=10,
    title=DEPARTMENT,
    title_fontsize=11,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_alpha(0.92)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
