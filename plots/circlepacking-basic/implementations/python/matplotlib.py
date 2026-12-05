"""anyplot.ai
circlepacking-basic: Circle Packing Chart
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-11
"""

import os
from itertools import combinations

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per hierarchy level, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FILL_ALPHA = 0.8  # fill opacity of every circle; outlines stay opaque
PAD = 0.05  # gap between a parent's rim and the cluster of its children, as a share of the cluster radius
HEADROOM = 0.34  # extra room above the children of a parent, for its label, as a share of the cluster radius
LEVEL_NAMES = ["Root", "Departments", "Teams"]  # legend entry per depth


def pack_circles(radii):
    """Place circles tangent to each other, as close to their centroid as possible; returns (n, 2) centers."""
    radii = np.asarray(radii, dtype=float)
    pos = np.zeros((len(radii), 2))
    placed = []
    for k in np.argsort(-radii):
        r = radii[k]
        if len(placed) == 1:
            pos[k] = (radii[placed[0]] + r, 0.0)
        elif placed:
            weights = radii[placed] ** 2
            centroid = (pos[placed] * weights[:, None]).sum(axis=0) / weights.sum()
            best, best_score = None, np.inf
            for a, b in combinations(placed, 2):
                ra, rb = radii[a] + r, radii[b] + r
                delta = pos[b] - pos[a]
                d = np.hypot(*delta)
                if d == 0 or d > ra + rb or d < abs(ra - rb):
                    continue
                t = (ra**2 - rb**2 + d**2) / (2 * d)
                h = np.sqrt(max(ra**2 - t**2, 0.0))
                mid = pos[a] + t * delta / d
                for sign in (1, -1):
                    cand = mid + sign * h * np.array([-delta[1], delta[0]]) / d
                    gaps = np.hypot(*(pos[placed] - cand).T) - radii[placed] - r
                    score = np.hypot(*(cand - centroid)) + r
                    if gaps.min() >= -1e-9 and score < best_score:
                        best, best_score = cand, score
            pos[k] = best
        placed.append(k)
    return pos


def enclose(centers, radii, steps=400):
    """Approximate smallest circle enclosing all circles; returns (center, radius)."""
    c = centers.mean(axis=0)
    for i in range(steps):
        far = np.argmax(np.hypot(*(centers - c).T) + radii)
        direction = centers[far] - c
        norm = np.hypot(*direction)
        if norm > 0:
            c = c + (direction + direction / norm * radii[far]) / (i + 2)
    return c, float(np.max(np.hypot(*(centers - c).T) + radii))


# Columns: set these to your table's column names
ID = "id"  # role: id
PARENT = "parent"  # role: parent
VALUE = "headcount"  # role: value
LABEL = "label"  # role: label

# Data: replace this block with your own hierarchy, for example df = pd.read_csv("tree.csv")
df = pd.DataFrame(
    {
        ID: ["company", "eng", "product", "ops", "sales"]
        + ["frontend", "backend", "devops", "qa"]
        + ["design", "research", "pm"]
        + ["hr", "finance", "legal", "admin"]
        + ["north", "south", "intl"],
        PARENT: [None] + ["company"] * 4 + ["eng"] * 4 + ["product"] * 3 + ["ops"] * 4 + ["sales"] * 3,
        VALUE: [np.nan] * 5 + [25, 35, 15, 20, 18, 12, 8, 10, 12, 6, 8, 22, 18, 28],
        LABEL: ["Company", "Engineering", "Product", "Operations", "Sales"]
        + ["Frontend", "Backend", "DevOps", "QA"]
        + ["Design", "Research", "PM"]
        + ["HR", "Finance", "Legal", "Admin"]
        + ["North", "South", "Intl"],
    }
)

# Plot: reads only df and the constants above
tree = df
while True:  # drop leaves without a value, and parents left without children
    stray = tree[tree[VALUE].isna() & ~tree[ID].isin(tree[PARENT])]
    if stray.empty:
        break
    tree = tree.drop(stray.index)
tree = tree.reset_index(drop=True)
ids = list(tree.index)  # rows are the nodes, so a repeated id stays a node of its own
row_of = dict(zip(tree[ID][::-1], ids[::-1], strict=True))  # first row of each id
parent_of = {i: row_of.get(p) if pd.notna(p) and row_of.get(p) != i else None for i, p in tree[PARENT].items()}
depth = {}
for node in ids:
    d, cur = 0, node
    while parent_of[cur] is not None:
        cur, d = parent_of[cur], d + 1
    depth[node] = d
kids = {node: [c for c in ids if parent_of[c] == node] for node in [None, *ids]}
top = kids[None][0] if len(kids[None]) == 1 else None  # several roots: an undrawn virtual root encloses them
groups = ids + ([None] if top is None else [])
leaf_value = tree[VALUE].to_dict()
name_of = tree[LABEL].to_dict()

# Bottom-up: a leaf's area is proportional to its value; a parent encloses its packed children
radius, offset = {}, {}
for node in ids:
    if not kids[node]:
        radius[node] = float(np.sqrt(leaf_value[node]))
for node in sorted(groups, key=lambda n: 1 if n is None else -depth[n]):
    if not kids[node]:
        continue
    r_kids = np.array([radius[k] for k in kids[node]])
    centers = pack_circles(r_kids)
    c, r_cluster = enclose(centers, r_kids)
    shift = np.array([0.0, HEADROOM * r_cluster])
    radius[node] = r_cluster * (1 + PAD) + shift[1]
    for k, p in zip(kids[node], centers, strict=True):
        offset[k] = p - c - shift

# Top-down: absolute centers
center = {top: np.zeros(2)}
for node in sorted(ids, key=lambda n: depth[n]):
    if node in offset:
        center[node] = center[parent_of[node]] + offset[node]

extent = radius.get(top, 1.0) * 1.04

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.03, right=0.97, top=0.91, bottom=0.10)
ax.set_aspect("equal")
ax.set_xlim(-extent, extent)
ax.set_ylim(-extent, extent)
ax.axis("off")
px_per_unit = fig.get_size_inches()[0] * fig.dpi * 0.94 / (2 * extent)

for node in sorted(ids, key=lambda n: depth[n]):
    x, y = center[node]
    ax.add_patch(
        patches.Circle(
            (x, y),
            radius[node],
            facecolor=to_rgba(IMPRINT_PALETTE[depth[node]], FILL_ALPHA),
            edgecolor=INK_SOFT,
            linewidth=1.0,
        )
    )
    if kids[node]:
        # Parent label sits in the headroom band above its children
        r_cluster = (radius[node] - HEADROOM * 0) / (1 + PAD + HEADROOM)
        ax.text(
            x,
            y + radius[node] - 1.1 * HEADROOM * r_cluster,
            name_of[node],
            ha="center",
            va="center",
            fontsize=9 if depth[node] == 0 else 7,
            fontweight="bold",
            color=INK,
        )
    else:
        fontsize = 7
        text_width = len(name_of[node]) * 0.6 * fontsize * fig.dpi / 72
        if text_width <= 1.6 * radius[node] * px_per_unit:
            ax.text(x, y, name_of[node], ha="center", va="center", fontsize=fontsize, color=INK)

ax.set_title("circlepacking-basic · python · matplotlib · anyplot.ai", fontsize=13, fontweight="bold", color=INK, pad=8)

legend_elements = [
    patches.Patch(facecolor=to_rgba(IMPRINT_PALETTE[i], FILL_ALPHA), edgecolor=INK_SOFT, label=name)
    for i, name in enumerate(LEVEL_NAMES)
]
leg = fig.legend(
    handles=legend_elements, loc="lower center", ncol=3, fontsize=8, frameon=True, bbox_to_anchor=(0.5, 0.02)
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
