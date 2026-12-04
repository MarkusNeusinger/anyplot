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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEED = 1  # seed of the force-directed layout
EDGE_GAP = 10  # points of visible edge between two connected node circles
LABEL_DARK, LABEL_LIGHT = "#1A1A17", "#FAF8F1"  # label inks, picked per node fill

# Columns: set these to your table's column names
SOURCE = "Person"  # role: source
TARGET = "Contact"  # role: target
SOURCE_GROUP = "Department"  # role: source_group
TARGET_GROUP = "Contact department"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
departments = {
    "Engineering": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Research": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Marketing": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "Design": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
department_of = {person: dept for dept, people in departments.items() for person in people}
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
    # Cross-department friendships
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(
    {
        SOURCE: [a for a, _ in friendships],
        TARGET: [b for _, b in friendships],
        SOURCE_GROUP: [department_of[a] for a, _ in friendships],
        TARGET_GROUP: [department_of[b] for _, b in friendships],
    }
)

# Plot: nodes, degrees and the layout all derive from df
people = pd.unique(df[[SOURCE, TARGET]].to_numpy().ravel())
index = {person: i for i, person in enumerate(people)}
group_of = dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)) | dict(zip(df[TARGET], df[TARGET_GROUP], strict=True))
groups = list(dict.fromkeys(group_of[person] for person in people))
group_color = {group: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, group in enumerate(groups)}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
degree = np.bincount(np.concatenate([src, tgt]), minlength=len(people))

# Node area in points^2 encodes degree; the radius in points drives the layout
node_area = 1250 + 110 * degree
node_radius = np.sqrt(node_area / np.pi) + 1.5

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.02, 0.03, 0.96, 0.75])
ax.set_facecolor(PAGE_BG)
width_pt = ax.get_position().width * fig.get_figwidth() * 72
height_pt = ax.get_position().height * fig.get_figheight() * 72
ax.set_xlim(0, width_pt)
ax.set_ylim(0, height_pt)
ax.axis("off")

# Force-directed layout (Fruchterman-Reingold) in point units, with node circles
# as bodies: connected nodes attract, all repel, and circles may not overlap
rng = np.random.default_rng(SEED)
box = np.array([width_pt, height_pt])
margin = node_radius.max() + 8
pos = rng.uniform(margin, box - margin, size=(len(people), 2))
k = np.sqrt(width_pt * height_pt / len(people)) * 0.5
min_dist = node_radius[:, None] + node_radius[None, :] + EDGE_GAP
steps = 600
for step in range(steps):
    diff = pos[:, None, :] - pos[None, :, :]
    dist = np.linalg.norm(diff, axis=2) + np.eye(len(people))
    force = ((k * k / dist**2) * (dist > 0))[:, :, None] * diff
    force = force.sum(axis=1)
    pull = pos[src] - pos[tgt]
    pull_force = (np.linalg.norm(pull, axis=1)[:, None] / k) * pull
    np.add.at(force, src, -pull_force)
    np.add.at(force, tgt, pull_force)
    overlap = np.clip(min_dist - dist, 0, None) * (1 - np.eye(len(people)))
    force += 4 * ((overlap / dist)[:, :, None] * diff).sum(axis=1)
    length = np.linalg.norm(force, axis=1, keepdims=True) + 1e-9
    pos += force / length * np.minimum(length, 12 * (1 - step / steps) + 0.5)
    pos = np.clip(pos, margin, box - margin)
for _ in range(300):  # settle: only separate circles that still touch
    diff = pos[:, None, :] - pos[None, :, :]
    dist = np.linalg.norm(diff, axis=2) + np.eye(len(people))
    overlap = np.clip(min_dist - dist, 0, None) * (1 - np.eye(len(people)))
    pos += 0.5 * ((overlap / dist)[:, :, None] * diff).sum(axis=1)
    pos = np.clip(pos, margin, box - margin)

# Edges: one soft ink, thinner than the nodes
for a, b in zip(src, tgt, strict=True):
    ax.add_patch(
        FancyArrowPatch(
            tuple(pos[a]),
            tuple(pos[b]),
            connectionstyle="arc3,rad=0.12",
            arrowstyle="-",
            shrinkA=0,
            shrinkB=0,
            color=INK_SOFT,
            linewidth=1.6,
            alpha=0.55,
            zorder=1,
        )
    )


def label_ink(fill):
    """Return the label ink with the higher contrast against a hex fill."""
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return LABEL_DARK if (lum + 0.05) / 0.0603 > 0.99 / (lum + 0.05) else LABEL_LIGHT


# Nodes with their names inside
for person, (x, y) in zip(people, pos, strict=True):
    fill = group_color[group_of[person]]
    ax.scatter(x, y, s=node_area[index[person]], c=fill, edgecolors=PAGE_BG, linewidths=2.5, zorder=2)
    ax.text(x, y, person, fontsize=9, fontweight="bold", ha="center", va="center", color=label_ink(fill), zorder=3)

# Style
title = "Social Network · network-basic · python · matplotlib · anyplot.ai"
fig.suptitle(title, fontsize=12, fontweight="medium", color=INK, y=0.965)

# Legend: department colors, with the meaning of node size in its title
legend_handles = [
    ax.scatter([], [], c=group_color[group], s=350, edgecolors=PAGE_BG, linewidths=2, label=group) for group in groups
]
leg = fig.legend(
    handles=legend_handles,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.915),
    ncol=len(groups),
    fontsize=10,
    title=f"{SOURCE_GROUP} (node size = number of connections)",
    title_fontsize=10,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_alpha(0.92)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
