""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import PathPatch
from matplotlib.path import Path


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted anchor for main branches past the eighth

# Imprint palette: all eight positions, one per main branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FONT_SIZES = [13, 11, 9, 8]  # center, main branch, second level, deeper levels (pt)
LINE_WIDTHS = [7.0, 4.0, 2.2, 1.3]  # main branch, second, third, deeper (pt): thinner at each level
LABEL_PAD = 0.05  # inches of underline beyond each end of a label

# Columns: set these to your table's column names
NODE = "node"  # role: node
PARENT = "parent"  # role: parent
LABEL = "label"  # role: label
SIBLING_ORDER = "sibling_order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("exhibition", None, "Bronze Age\nExhibition", None),
    ("collection", "exhibition", "Collection", 1),
    ("object_list", "collection", "Object list", 1),
    ("loans", "collection", "Loans", 2),
    ("partners", "loans", "Partner museums", 1),
    ("insurance", "loans", "Insurance", 2),
    ("condition", "collection", "Condition reports", 3),
    ("conservation", "exhibition", "Conservation", 4),
    ("cleaning", "conservation", "Cleaning", 1),
    ("mounts", "conservation", "Mounts", 2),
    ("climate", "conservation", "Climate", 3),
    ("humidity", "climate", "Humidity logs", 1),
    ("light_levels", "climate", "Light levels", 2),
    ("research", "exhibition", "Research", 2),
    ("archive", "research", "Excavation archive", 1),
    ("radiocarbon", "research", "Radiocarbon dates", 2),
    ("essays", "research", "Catalogue essays", 3),
    ("design", "exhibition", "Design", 3),
    ("floor_plan", "design", "Floor plan", 1),
    ("showcases", "design", "Showcases", 2),
    ("lighting", "design", "Lighting", 3),
    ("label_texts", "design", "Label texts", 4),
    ("outreach", "exhibition", "Outreach", 5),
    ("schools", "outreach", "School workshops", 1),
    ("tours", "outreach", "Guided tours", 2),
    ("press", "outreach", "Press preview", 3),
    ("budget", "exhibition", "Budget", 6),
    ("grants", "budget", "Heritage grants", 1),
    ("sponsors", "budget", "Sponsorship", 2),
    ("tickets", "budget", "Ticket pricing", 3),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])

# Plot: reads only df and the constants above
ordered = df.sort_values(SIBLING_ORDER, kind="stable", na_position="last") if SIBLING_ORDER in df else df
node_ids = ordered[NODE].astype(str).tolist()
known = set(node_ids)
parents = [str(p) if pd.notna(p) and str(p) != "" else "" for p in ordered[PARENT]]
texts = [str(t) if pd.notna(t) else n for t, n in zip(ordered[LABEL], node_ids, strict=True)]
label_of = dict(zip(node_ids, texts, strict=True))

# The central topic is the first row of df without a parent; rows whose parent is unknown hang on it
first_rows = df[NODE].astype(str).tolist()
roots = [n for n, p in zip(node_ids, parents, strict=True) if p not in known]
center = next((n for n in first_rows if n in roots), first_rows[0])
children = {n: [] for n in node_ids}
parent_of = {}
for node, par in zip(node_ids, parents, strict=True):
    if node != center:
        parent_of[node] = par if par in known else center
        children[parent_of[node]].append(node)

# Depth and side of every node, breadth-first from the center; main branches split evenly left/right
mains = children[center]
n_right = int(np.ceil(len(mains) / 2))
depth = {center: 0}
side = {m: (1 if i < n_right else -1) for i, m in enumerate(mains)}
branch = {m: i for i, m in enumerate(mains)}
bfs = [center]
for node in bfs:
    for child in children[node]:
        if child not in depth:
            depth[child] = depth[node] + 1
            side.setdefault(child, side.get(node, 1))
            branch.setdefault(child, branch.get(node, 0))
            bfs.append(child)

# Figure in inch units: 1 data unit = 1 inch, so measured text widths place the lines
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 0.92])
ax.set_facecolor(PAGE_BG)
half_w, half_h = 4.0, 4.5 * 0.92 / 2
ax.set_xlim(-half_w, half_w)
ax.set_ylim(-half_h, half_h)
ax.axis("off")

label_artists = {}
for node in bfs:
    d = depth[node]
    label_artists[node] = ax.text(
        0,
        0,
        label_of[node],
        fontsize=FONT_SIZES[min(d, len(FONT_SIZES) - 1)],
        fontweight="bold" if d <= 1 else "normal",
        color=PAGE_BG if d == 0 else INK,
        ha="center" if d == 0 else ("left" if side[node] > 0 else "right"),
        va="center" if d == 0 else "bottom",
        linespacing=1.1,
        zorder=5,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": INK, "edgecolor": "none"} if d == 0 else None,
    )
renderer = fig.canvas.get_renderer()
width = {n: label_artists[n].get_window_extent(renderer).width / fig.dpi + 2 * LABEL_PAD for n in bfs}
center_half = (width[center] - 2 * LABEL_PAD) / 2 + 0.4 * FONT_SIZES[0] / 72

# Horizontal layout: each node's underline starts one gap past its parent's end; the gap fits the widest chain
chain = {center: 0.0}
for node in bfs[1:]:
    chain[node] = chain[parent_of[node]] + width[node]
deepest = [(half_w - 0.08 - center_half - chain[n]) / depth[n] for n in bfs[1:]]
gap = float(np.clip(min(deepest, default=0.4), 0.12, 0.45))
x_start, x_end = {}, {center: 0.0}
for node in bfs[1:]:
    parent = parent_of[node]
    base = side[node] * center_half if parent == center else x_end[parent]
    x_start[node] = base + side[node] * gap
    x_end[node] = x_start[node] + side[node] * width[node]

# Vertical layout: leaves take evenly spaced slots per side, a parent sits at the mean of its children
y = {center: 0.0}
for s in (1, -1):
    slots, stack = [], [m for m in reversed(mains) if side[m] == s]
    while stack:
        node = stack.pop()
        if node in mains and slots:
            slots.append(None)  # spacer between main branches
        if children[node]:
            stack.extend(reversed(children[node]))
        else:
            slots.append(node)
    spacing = min(0.34, (2 * half_h - 0.25) / max(len(slots) - 0.4 * slots.count(None), 1))
    pos = 0.0
    for slot in slots:
        pos -= spacing * (0.6 if slot is None else 1.0)
        if slot is not None:
            y[slot] = pos
    for node in reversed(bfs):
        if node != center and side[node] == s and children[node]:
            y[node] = float(np.mean([y[c] for c in children[node]]))
    side_nodes = [n for n in bfs if n != center and side[n] == s]
    if side_nodes:
        mid = (max(y[n] for n in side_nodes) + min(y[n] for n in side_nodes)) / 2
        for n in side_nodes:
            y[n] -= mid

# Branches: a smooth S-curve from the parent's end into an underline beneath the label
for node in bfs[1:]:
    parent = parent_of[node]
    x0, y0 = (0.0, 0.0) if parent == center else (x_end[parent], y[parent])
    x1, y1 = x_start[node], y[node]
    bend = (x1 - x0) * 0.55
    path = Path(
        [(x0, y0), (x0 + bend, y0), (x1 - bend, y1), (x1, y1), (x_end[node], y1)],
        [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO],
    )
    line_w = LINE_WIDTHS[min(depth[node], len(LINE_WIDTHS)) - 1]
    ax.add_patch(
        PathPatch(
            path,
            facecolor="none",
            edgecolor=IMPRINT_PALETTE[branch[node]] if branch[node] < len(IMPRINT_PALETTE) else INK_MUTED,
            linewidth=line_w,
            capstyle="round",
            joinstyle="round",
            zorder=4 - min(depth[node], 3),
        )
    )
    text_x = x_start[node] + side[node] * LABEL_PAD
    label_artists[node].set_position((text_x, y1 + line_w / 144 + 0.015))

# Style
ax.set_title(
    "mindmap-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=6, y=1.02
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
