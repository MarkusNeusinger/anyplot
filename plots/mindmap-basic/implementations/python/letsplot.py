""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout in pixels of the 800 x 450 base canvas
CANVAS_W, CANVAS_H = 800, 450
LINE_WIDTH = {1: 3.4, 2: 2.0, 3: 1.1}  # thinner at each level
TEXT_SIZE = {0: 7.0, 1: 6.2, 2: 5.6, 3: 5.2}  # geom_text size N prints about 2N px
GAP = 26  # horizontal run of each curve, px
ROW = 31  # vertical distance between neighbouring outer ideas, px
MARGIN = 12  # canvas margin at the left, right and bottom, px
BRANCH_GAP = 12  # extra space between two main branches, px
LIFT = {1: 9, 2: 6, 3: 5}  # label rise above its own line, px: half the line width plus a small gap


def text_px(label, depth):
    """Estimated printed width of a label in px (bold labels at depth 0 and 1 run wider)."""
    return len(str(label)) * 2 * TEXT_SIZE[min(depth, 3)] * (0.66 if depth <= 1 else 0.62)


# Columns: set these to your table's column names
NODE = "node"  # role: node
PARENT = "parent"  # role: parent
LABEL = "label"  # role: label
SIBLING_ORDER = "sibling_order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("district", None, "Riverside District", None),
    ("parks", "district", "Parks", 1),
    ("playgrounds", "parks", "Playgrounds", 1),
    ("trees", "parks", "Tree planting", 2),
    ("gardens", "parks", "Community gardens", 3),
    ("libraries", "district", "Libraries", 2),
    ("hours", "libraries", "Longer opening hours", 1),
    ("ebooks", "libraries", "Digital lending", 2),
    ("story_hours", "libraries", "Story hours", 3),
    ("toddlers", "story_hours", "Toddlers", 1),
    ("teens", "story_hours", "Teens", 2),
    ("transit", "district", "Transit", 3),
    ("buses", "transit", "Bus routes", 1),
    ("night_bus", "buses", "Night buses", 1),
    ("school_bus", "buses", "School lines", 2),
    ("bike_lanes", "transit", "Bike lanes", 2),
    ("tram", "transit", "Tram extension", 3),
    ("waste", "district", "Waste", 4),
    ("recycling", "waste", "Recycling", 1),
    ("glass", "recycling", "Glass banks", 1),
    ("bulky", "recycling", "Bulky items", 2),
    ("cleaning", "waste", "Street cleaning", 2),
    ("compost", "waste", "Compost bins", 3),
    ("safety", "district", "Safety", 5),
    ("lighting", "safety", "Street lighting", 1),
    ("crosswalks", "safety", "Safer crosswalks", 2),
    ("fire", "safety", "Fire station", 3),
    ("health", "district", "Health", 6),
    ("clinic", "health", "Walk-in clinic", 1),
    ("vaccines", "health", "Vaccination days", 2),
    ("care", "health", "Senior care", 3),
    ("home_visits", "care", "Home visits", 1),
    ("day_center", "care", "Day center", 2),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])

# Plot: reads only df and the constants above
tree = df.copy()
tree[NODE] = tree[NODE].astype(str)
is_root = tree[PARENT].isna() | (tree[PARENT].astype(str).str.strip() == "")
tree[PARENT] = tree[PARENT].where(~is_root, None)
tree["_order"] = pd.to_numeric(tree[SIBLING_ORDER], errors="coerce")
tree["_row"] = np.arange(len(tree))
tree = tree.sort_values(["_order", "_row"], na_position="last", kind="stable")

root_id = tree.loc[is_root.loc[tree.index], NODE].iloc[0]
labels = dict(zip(tree[NODE], tree[LABEL].astype(str), strict=True))
parent_of = {n: (None if pd.isna(p) else str(p)) for n, p in zip(tree[NODE], tree[PARENT], strict=True)}
children = {}
for node_id, parent_id in parent_of.items():
    if parent_id is not None:
        children.setdefault(parent_id, []).append(node_id)

# Depth and main branch of every idea, walking down from the centre
depth, branch = {root_id: 0}, {}
queue = [root_id]
while queue:
    current = queue.pop(0)
    for child in children.get(current, []):
        depth[child] = depth[current] + 1
        branch[child] = child if current == root_id else branch[current]
        queue.append(child)

mains = children.get(root_id, [])
leaf_count = {m: sum(1 for n, b in branch.items() if b == m and not children.get(n)) for m in mains}

# Split the main branches, in order, where the two sides hold the most equal number of outer ideas
total = sum(leaf_count.values())
split = min(range(len(mains) + 1), key=lambda k: abs(2 * sum(leaf_count[m] for m in mains[:k]) - total))
split = max(split, 1) if len(mains) > 1 else len(mains)
sides = {1: mains[:split], -1: mains[split:][::-1]}  # right side top to bottom, left side clockwise

# Vertical positions: outer ideas stacked in order, each parent centred on its children
y_pos, side_of = {}, {}
for sign, side_mains in sides.items():
    cursor = 0.0
    for m in side_mains:
        stack = [m]
        while stack:
            current = stack.pop()
            side_of[current] = sign
            kids = children.get(current, [])
            if kids:
                stack.extend(kids[::-1])
            else:
                y_pos[current] = -cursor
                cursor += ROW
        cursor += BRANCH_GAP
    shift = (cursor - ROW - BRANCH_GAP) / 2
    for n in [n for n in y_pos if side_of[n] == sign]:
        y_pos[n] += shift
for current in sorted(branch, key=lambda n: -depth[n]):
    if children.get(current):
        y_pos[current] = np.mean([y_pos[k] for k in children[current]])
y_pos[root_id] = 0.0

# Horizontal positions: each idea's underline starts one curve-run after its parent's underline ends
root_half = text_px(labels[root_id], 0) / 2 + 12
start_x, end_x = {}, {}
for current in sorted(branch, key=lambda n: depth[n]):
    sign = side_of[current]
    parent_end = sign * root_half if depth[current] == 1 else end_x[parent_of[current]]
    start_x[current] = parent_end + sign * GAP
    end_x[current] = start_x[current] + sign * (text_px(labels[current], depth[current]) + 6)

# Curves (parent's line end to the idea's line start, horizontal tangents) plus each idea's underline
t = np.linspace(0, 1, 40)
paths = []
for current in branch:
    parent_id = parent_of[current]
    x0 = 0.0 if depth[current] == 1 else end_x[parent_id]
    y0 = y_pos[parent_id]
    x1, y1 = start_x[current], y_pos[current]
    mid = (x0 + x1) / 2 if depth[current] > 1 else x0 + (x1 - x0) * 0.6
    bx = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * mid + 3 * (1 - t) * t**2 * mid + t**3 * x1
    by = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t**2 * y1 + t**3 * y1
    xs = np.append(bx, end_x[current])
    ys = np.append(by, y1)
    paths.append(
        pd.DataFrame({"x": xs, "y": ys, "id": current, "branch": labels[branch[current]], "depth": depth[current]})
    )
paths = pd.concat(paths, ignore_index=True)

ideas = pd.DataFrame(
    {
        "x": [start_x[n] + side_of[n] * 4 for n in branch],
        "y": [y_pos[n] + LIFT[min(depth[n], 3)] for n in branch],
        "text": [labels[n] for n in branch],
        "depth": [depth[n] for n in branch],
        "side": [side_of[n] for n in branch],
    }
)
branch_names = [labels[m] for m in mains]

# One data unit is one px of the base canvas, so the estimated label widths match the underlines
half_w = max(np.max(np.abs(paths["x"])) + 4, CANVAS_W / 2 - MARGIN)
half_h = max(np.max(np.abs(paths["y"])) + 20, (CANVAS_H - 60) / 2)

plot = ggplot() + theme_void()
for level in sorted(paths["depth"].unique()):
    plot += geom_path(
        aes(x="x", y="y", group="id", color="branch"),
        data=paths[paths["depth"] == level],
        size=LINE_WIDTH[min(level, 3)],
        tooltips="none",
    )
for level in sorted(ideas["depth"].unique()):
    for sign, anchor in ((1, 0), (-1, 1)):
        subset = ideas[(ideas["depth"] == level) & (ideas["side"] == sign)]
        if len(subset):
            plot += geom_text(
                aes(x="x", y="y", label="text"),
                data=subset,
                size=TEXT_SIZE[min(level, 3)],
                hjust=anchor,
                vjust=0,
                color=INK if level == 1 else INK_SOFT,
                fontface="bold" if level == 1 else "plain",
            )
plot += geom_label(
    aes(x="x", y="y", label="text"),
    data=pd.DataFrame({"x": [0.0], "y": [0.0], "text": [labels[root_id]]}),
    size=TEXT_SIZE[0],
    fill=INK,
    color=PAGE_BG,
    fontface="bold",
    label_padding=0.6,
    label_r=0.4,
    label_size=0,
)

# Style
title = "mindmap-basic · python · letsplot · anyplot.ai"
plot += (
    scale_color_manual(values=IMPRINT_PALETTE, limits=branch_names)
    + scale_x_continuous(limits=[-half_w, half_w], expand=[0, 0])
    + scale_y_continuous(limits=[-half_h, half_h], expand=[0, 0])
    + labs(title=title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(color=INK, size=16, face="bold", hjust=0.5),
        legend_position="none",
        plot_margin=[16, MARGIN, MARGIN, MARGIN],
    )
    + ggsize(CANVAS_W, CANVAS_H)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
