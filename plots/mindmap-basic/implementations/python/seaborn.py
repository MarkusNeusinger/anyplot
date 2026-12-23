""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
LABEL_PT = [10.5, 10, 8.5, 8]  # label size by depth: center, main branch, then finer ideas
LINE_PT = 5.5  # width of a main-branch line; each deeper level is thinner
LINE_TAPER = 0.55
TEXT_PAD = 0.05  # inches between a label and the ends of its line
BRANCH_GAP = 0.6  # extra leaf slots between two main branches on one side
MAIN_CURVE = 2.2  # the curves leaving the center are this much longer than deeper ones


def text_width(text, size, weight):
    """Width of a one-line label in inches."""
    return TextPath((0, 0), text, size=size, prop=FontProperties(weight=weight)).get_extents().width / 72


# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Label"  # role: label
SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("town", None, "Net-zero town", None),
    ("power", "town", "Clean power", 1),
    ("rooftop", "power", "Rooftop solar", 1),
    ("schools", "rooftop", "Schools", 1),
    ("depots", "rooftop", "Bus depots", 2),
    ("wind", "power", "Wind farm", 2),
    ("storage", "power", "Batteries", 3),
    ("nature", "town", "Nature", 2),
    ("trees", "nature", "Tree planting", None),
    ("wetland", "nature", "Wetlands", None),
    ("homes", "town", "Buildings", 3),
    ("heat_pumps", "homes", "Heat pumps", 1),
    ("insulation", "homes", "Insulation", 2),
    ("lofts", "insulation", "Lofts", 1),
    ("glazing", "insulation", "Glazing", 2),
    ("heat_net", "homes", "Heat network", 3),
    ("funding", "town", "Funding", 4),
    ("bonds", "funding", "Green bonds", 1),
    ("grants", "funding", "Grants", 2),
    ("coop", "funding", "Energy co-op", 3),
    ("transport", "town", "Transport", 5),
    ("ebus", "transport", "E-buses", 1),
    ("cycling", "transport", "Cycle lanes", 2),
    ("chargers", "transport", "EV chargers", 3),
    ("kerbside", "chargers", "Kerbside", 1),
    ("rapid", "chargers", "Rapid hubs", 2),
    ("tracking", "town", "Monitoring", 6),
    ("inventory", "tracking", "CO₂ inventory", 1),
    ("meters", "tracking", "Smart meters", 2),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])
df[SIBLING_ORDER] = df[SIBLING_ORDER].astype("Int64")

# Plot: reads only df and the constants above
node_ids = df[NODE].astype("string")
parent_ids = df[PARENT].astype("string").fillna("").str.strip()
root = node_ids[parent_ids == ""].iloc[0]
labels = dict(zip(node_ids, df[LABEL].astype("string").fillna(node_ids), strict=True))

# Tree: children in sibling order (unordered ideas keep the table's order), then depth and main branch
rank = pd.to_numeric(df[SIBLING_ORDER], errors="coerce")
order = rank.sort_values(kind="stable", na_position="last").index
children = {}
for node, parent in zip(node_ids[order], parent_ids[order], strict=True):
    if parent:
        children.setdefault(parent, []).append(node)

depth, branch, kids, tree_order = {root: 0}, {}, {}, [root]
for node in tree_order:
    kids[node] = [child for child in children.get(node, []) if child not in depth]
    for child in kids[node]:
        depth[child] = depth[node] + 1
        branch[child] = child if node == root else branch[node]
        tree_order.append(child)

# Sides: main branches run clockwise, the first half down the right, the rest up the left
mains = children.get(root, [])
n_right = (len(mains) + 1) // 2
side_mains = {1: mains[:n_right], -1: mains[n_right:][::-1]}
side = {node: (1 if mains.index(branch[node]) < n_right else -1) for node in tree_order[1:]}
branch_color = {main: IMPRINT_PALETTE[i] for i, main in enumerate(mains)}

# Canvas in inches, so one data unit is one inch and text widths fit the layout directly
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0, right=1, bottom=0.02, top=0.9)
width_in, height_in = 8.0, 4.5 * 0.88
usable_height = height_in - 0.45

# Vertical: leaves share each side's height evenly, every parent sits at the mean of its children
y = {root: 0.0}
for main_list in side_mains.values():
    stack, leaves = list(reversed(main_list)), []
    while stack:
        node = stack.pop()
        if kids[node]:
            stack.extend(reversed(kids[node]))
        else:
            leaves.append(node)
    slots, slot = {}, -1.0
    for i, leaf in enumerate(leaves):
        slot += 1 + (BRANCH_GAP if i and branch[leaf] != branch[leaves[i - 1]] else 0)
        slots[leaf] = slot
    step = min(0.5, usable_height / max(slot, 1))
    for leaf, k in slots.items():
        y[leaf] = (slot / 2 - k) * step
for node in reversed(tree_order[1:]):
    if kids[node]:
        y[node] = float(np.mean([y[c] for c in kids[node]]))

# Horizontal: one column per depth and side, as wide as its longest label
font_pt = {n: LABEL_PT[min(depth[n], len(LABEL_PT) - 1)] for n in tree_order}
font_weight = {n: "bold" if depth[n] <= 1 else "normal" for n in tree_order}
text_w = {n: text_width(labels[n], font_pt[n], font_weight[n]) for n in tree_order}
root_half = text_w[root] / 2 + 0.6 * font_pt[root] / 72
col_w, col_weight = {}, {}
for n in tree_order[1:]:
    key = (side[n], depth[n])
    col_w[key] = max(col_w.get(key, 0.0), text_w[n] + 2 * TEXT_PAD)
    col_weight[key] = MAIN_CURVE if depth[n] == 1 else 1.0
free_width = width_in - 0.5 - 2 * root_half - sum(col_w.values())
unit = float(np.clip(free_width / max(sum(col_weight.values()), 1), 0.12, 0.6))
col_start, extent = {}, {1: root_half, -1: root_half}
for s, d in sorted(col_w, key=lambda key: key[1]):
    col_start[(s, d)] = extent[s] + unit * col_weight[(s, d)]
    extent[s] = col_start[(s, d)] + col_w[(s, d)]
node_start = {n: col_start[(side[n], depth[n])] for n in tree_order[1:]}
node_end = {n: node_start[n] + text_w[n] + 2 * TEXT_PAD for n in tree_order[1:]}

# Lines: a smooth S-curve from the parent's line end, then a straight run under the label
t = np.linspace(0, 1, 60)
ease = 3 * t**2 - 2 * t**3
parent_of = dict(zip(node_ids, parent_ids, strict=True))
segments = []
for n in tree_order[1:]:
    s, parent = side[n], parent_of[n]
    x0, y0 = (s * root_half * 0.5, 0.0) if parent == root else (s * node_end[parent], y[parent])
    xs = np.r_[x0 + (s * node_start[n] - x0) * t, s * node_end[n]]
    ys = np.r_[y0 + (y[n] - y0) * ease, y[n]]
    segments.append(pd.DataFrame({"x": xs, "y": ys, "edge": n, "branch": branch[n], "level": depth[n]}))
edges = pd.concat(segments, ignore_index=True)
line_sizes = {d: LINE_PT * LINE_TAPER ** (d - 1) for d in edges["level"].unique()}

sns.lineplot(
    data=edges,
    x="x",
    y="y",
    hue="branch",
    palette=branch_color,
    size="level",
    sizes=line_sizes,
    units="edge",
    estimator=None,
    sort=False,
    legend=False,
    solid_capstyle="round",
    ax=ax,
)

# Labels: above their own line, reading away from the center on each side
for n in tree_order[1:]:
    s = side[n]
    lift = line_sizes[depth[n]] / 2 / 72 + 0.025
    ax.text(
        s * (node_start[n] + TEXT_PAD),
        y[n] + lift,
        labels[n],
        ha="left" if s > 0 else "right",
        va="bottom",
        fontsize=font_pt[n],
        fontweight=font_weight[n],
        color=INK,
    )
ax.text(
    0,
    0,
    labels[root],
    ha="center",
    va="center",
    fontsize=font_pt[root],
    fontweight="bold",
    color=PAGE_BG,
    bbox={"boxstyle": "round,pad=0.6", "facecolor": INK, "edgecolor": "none"},
    zorder=5,
)

# Style
center_x = (extent[1] - extent[-1]) / 2
ax.set_xlim(center_x - width_in / 2, center_x + width_in / 2)
ax.set_ylim(-height_in / 2 + 0.1, height_in / 2 + 0.1)
ax.set_axis_off()
ax.set_title("mindmap-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=6)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
