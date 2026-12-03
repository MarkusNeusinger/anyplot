"""anyplot.ai
circlepacking-basic: Circle Packing Chart
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-11
"""

import os

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one position per hierarchy depth, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 0.6  # gap between sibling circles and between a circle and its parent's edge, in leaf-radius units

LABEL_SLACK = 1.8  # extra room inside a branch circle's edge for its label, in leaf-radius units

# Columns: set these to your table's column names
ID = "Node"  # role: id
PARENT = "Parent"  # role: parent
VALUE = "Headcount"  # role: value
LABEL = "Name"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("hierarchy.csv")
nodes = [
    ("Company", None, None),
    ("Engineering", "Company", None),
    ("Product", "Company", None),
    ("Operations", "Company", None),
    ("Sales", "Company", None),
    ("Frontend", "Engineering", 25),
    ("Backend", "Engineering", 35),
    ("DevOps", "Engineering", 15),
    ("QA", "Engineering", 20),
    ("Design", "Product", 18),
    ("Research", "Product", 12),
    ("PM", "Product", 8),
    ("HR", "Operations", 10),
    ("Finance", "Operations", 12),
    ("Legal", "Operations", 6),
    ("Admin", "Operations", 8),
    ("North", "Sales", 22),
    ("South", "Sales", 18),
    ("Intl", "Sales", 28),
]
df = pd.DataFrame(nodes, columns=[ID, PARENT, VALUE])
df[LABEL] = df[ID]


# Plot: reads only df and the constants above
def pack_siblings(radii):
    """Pack circles tightly: each new one touches two placed circles; returns centers and the enclosing circle."""
    order = np.argsort(-np.asarray(radii))
    pos = np.zeros((len(radii), 2))
    placed = []
    for k in order:
        r = radii[k]
        if not placed:
            pos[k] = (0.0, 0.0)
        elif len(placed) == 1:
            pos[k] = (radii[placed[0]] + r, 0.0)
        else:
            centroid = np.average(pos[placed], axis=0, weights=np.asarray(radii)[placed] ** 2)
            best, best_d = None, np.inf
            for a in placed:
                for b in placed:
                    if a >= b:
                        continue
                    r1, r2 = radii[a] + r, radii[b] + r
                    delta = pos[b] - pos[a]
                    dist = np.hypot(*delta)
                    along = (r1**2 - r2**2 + dist**2) / (2 * dist)
                    h2 = r1**2 - along**2
                    if h2 < 0:
                        continue
                    base = pos[a] + along * delta / dist
                    normal = np.array([-delta[1], delta[0]]) / dist
                    for cand in (base + np.sqrt(h2) * normal, base - np.sqrt(h2) * normal):
                        gaps = np.hypot(*(pos[placed] - cand).T) - (np.asarray(radii)[placed] + r)
                        d = np.hypot(*(cand - centroid))
                        if gaps.min() > -1e-9 and d < best_d:
                            best, best_d = cand, d
            pos[k] = best
        placed.append(k)
    center = pos.mean(axis=0)
    for i in range(4000):
        far = np.argmax(np.hypot(*(pos - center).T) + radii)
        center = center + (pos[far] - center) / (i + 2)
    enclosing = np.max(np.hypot(*(pos - center).T) + radii)
    return pos - center, enclosing


known = set(df[ID])
parent_of = {n: (p if p in known else None) for n, p in zip(df[ID], df[PARENT], strict=True)}
value_of = dict(zip(df[ID], df[VALUE], strict=True))
children = {}
for n, p in parent_of.items():
    children.setdefault(p, []).append(n)
# One top-level node is the root; several share an invisible root (None) so they pack together
root = children[None][0] if len(children[None]) == 1 else None
nodes = list(df[ID]) if root is not None else [None, *df[ID]]


def depth_of(node):
    if node is None:
        return -1
    return 0 if parent_of[node] is None else 1 + depth_of(parent_of[node])


depth = {node: depth_of(node) for node in nodes}

# Leaf area is proportional to value; branches wrap their packed children
radius, offset = {}, {}
for node in sorted(nodes, key=lambda n: -depth[n]):
    if node not in children:
        radius[node] = np.sqrt(value_of[node])
        continue
    kids = children[node]
    centers, enclosing = pack_siblings(np.array([radius[k] + GAP / 2 for k in kids]))
    radius[node] = enclosing + GAP + LABEL_SLACK
    # Turn the packing so its emptiest stretch of edge faces up, where the branch label sits
    rim = np.radians(np.arange(0, 360, 3))
    edge = np.column_stack([np.cos(rim), np.sin(rim)]) * radius[node]
    room = np.min([np.hypot(*(edge - c).T) - (radius[k] + GAP / 2) for k, c in zip(kids, centers, strict=True)], axis=0)
    turn = np.pi / 2 - rim[np.argmax(room)]
    rot = np.array([[np.cos(turn), -np.sin(turn)], [np.sin(turn), np.cos(turn)]])
    for k, c in zip(kids, centers, strict=True):
        offset[k] = rot @ c

center = {}
for node in sorted(nodes, key=lambda n: depth[n]):
    center[node] = np.zeros(2) if node == root else center[parent_of[node]] + offset[node]
scale = 1 / radius[root]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.axis("off")
lim = 1.04
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
fig.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.92)
ax.apply_aspect()
pt_per_unit = ax.get_window_extent().width * 72 / fig.dpi / (2 * lim)

# Circles, outermost first so children sit on top of their parents
for node in sorted(df[ID], key=lambda n: depth[n]):
    ax.add_patch(
        patches.Circle(
            center[node] * scale,
            radius[node] * scale,
            facecolor=IMPRINT_PALETTE[depth[node]],
            edgecolor=INK_SOFT,
            linewidth=1.0,
            alpha=0.85,
        )
    )

labels = dict(zip(df[ID], df[LABEL], strict=True))
for node in df[ID]:
    r_pt = radius[node] * scale * pt_per_unit
    if node not in children:
        # Leaf: label inside when the name fits the circle at a readable size
        fontsize = min(10, 1.7 * r_pt / (0.62 * len(labels[node])))
        if fontsize >= 6:
            ax.text(*(center[node] * scale), labels[node], ha="center", va="center", fontsize=fontsize, color=INK)
        continue
    # Branch: label on the edge at the boundary point farthest from every child, leaning toward the top
    kids = children[node]
    angles = np.radians(np.arange(0, 360, 3))
    edge = np.column_stack([np.cos(angles), np.sin(angles)]) * radius[node]
    clearance = np.min([np.hypot(*(edge - offset[k]).T) - radius[k] for k in kids], axis=0)
    score = clearance - 0.25 * radius[node] * (1 - np.sin(angles)) / 2
    spot = edge[np.argmax(score)] * (1 - LABEL_SLACK * 0.45 / radius[node])
    fontsize = 12 if node == root else 9
    ax.text(
        *((center[node] + spot) * scale),
        labels[node],
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="bold",
        color=INK,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8},
    )

# Style
ax.set_title("circlepacking-basic · python · matplotlib · anyplot.ai", fontsize=13, fontweight="bold", color=INK, pad=8)
legend_elements = [
    patches.Patch(
        facecolor=IMPRINT_PALETTE[d], edgecolor=INK_SOFT, alpha=0.85, label=f"Level {d}" + (" (root)" if d == 0 else "")
    )
    for d in range(max(depth.values()) + 1)
]
leg = ax.legend(handles=legend_elements, loc="upper right", fontsize=9, title="Hierarchy depth", title_fontsize=9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
