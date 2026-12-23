""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per main branch, in sibling order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: sizes per depth (1 = main branch); deeper levels take the last entry
LINE_SIZE = [2.6, 1.5, 0.8]  # line width, thinner at each level
FONT_SIZE = [10.5, 8.5, 8.0]  # label size in pt
CENTER_FONT = 12.0
CHAR_EM = 0.63  # average glyph width of the sans font, in em
BOLD_WIDEN = 1.15  # bold glyphs run this much wider
LABEL_PAD = 0.08  # inches of line before and after a label
BRANCH_GAP = 0.26  # inches of curve between a parent's line end and its child
CANVAS_W, CANVAS_H = 8.0, 4.5  # inches, landscape canvas

# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Label"  # role: label
SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("shop", "", "Farm shop", np.nan),
    ("produce", "shop", "Produce", 1),
    ("veg", "produce", "Vegetables", 1),
    ("tomatoes", "veg", "Tomatoes", 1),
    ("lettuce", "veg", "Lettuce", 2),
    ("fruit", "produce", "Fruit", 2),
    ("berries", "fruit", "Strawberries", 1),
    ("apples", "fruit", "Cider apples", 2),
    ("herbs", "produce", "Fresh herbs", 3),
    ("dairy", "shop", "Dairy & eggs", 2),
    ("eggs", "dairy", "Free-range eggs", 1),
    ("cheese", "dairy", "Farmhouse cheese", 2),
    ("yogurt", "dairy", "Set yogurt", 3),
    ("bakery", "shop", "Bakery", 3),
    ("sourdough", "bakery", "Sourdough loaves", 1),
    ("pies", "bakery", "Seasonal pies", 2),
    ("jam", "bakery", "Jams & chutneys", 3),
    ("suppliers", "shop", "Suppliers", 4),
    ("neighbours", "suppliers", "Nearby farms", 1),
    ("mill", "suppliers", "Local flour mill", 2),
    ("packaging", "suppliers", "Packaging", 3),
    ("marketing", "shop", "Marketing", 5),
    ("stall", "marketing", "Market stall", 1),
    ("online", "marketing", "Online", 2),
    ("recipes", "online", "Recipes", 1),
    ("photos", "online", "Photos", 2),
    ("tasting", "marketing", "Tasting days", 3),
    ("operations", "shop", "Operations", 6),
    ("cold", "operations", "Cold storage", 1),
    ("hours", "operations", "Opening hours", 2),
    ("rota", "operations", "Staff rota", 3),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])

# Plot: reads only df and the constants above
nodes = df.reset_index(drop=True)
nodes[NODE] = nodes[NODE].astype(str)
# The central topic is the idea whose parent is empty or names no idea of the table
has_parent = nodes[PARENT].astype(str).isin(nodes[NODE]) & nodes[PARENT].notna()
parent_of = dict(zip(nodes.loc[has_parent, NODE], nodes.loc[has_parent, PARENT].astype(str), strict=True))
label_of = dict(zip(nodes[NODE], nodes[LABEL].astype(object).fillna(nodes[NODE]).astype(str), strict=True))
root = nodes.loc[~has_parent, NODE].iloc[0]

# Children in sibling order; ideas without an order keep the data's order after the ordered ones
order_key = pd.to_numeric(nodes[SIBLING_ORDER], errors="coerce").fillna(np.inf)
ordered = nodes.assign(_key=order_key, _row=np.arange(len(nodes))).sort_values(["_key", "_row"])
children = {n: [] for n in nodes[NODE]}
for child in ordered[NODE]:
    if child in parent_of and parent_of[child] in children:
        children[parent_of[child]].append(child)

# Main branches: the first half grows to the right, the rest to the left
mains = children[root]
n_right = int(np.ceil(len(mains) / 2))
depth, side, color = {root: 0}, {root: 0}, {root: INK}
queue = []
for i, main in enumerate(mains):
    depth[main], side[main], color[main] = 1, 1 if i < n_right else -1, IMPRINT_PALETTE[i]
    queue.append(main)
bfs = []
while queue:
    node = queue.pop(0)
    bfs.append(node)
    for child in children[node]:
        depth[child], side[child], color[child] = depth[node] + 1, side[node], color[node]
        queue.append(child)

# Text widths in inches, so each line runs exactly under its label
font_of = {n: FONT_SIZE[min(depth[n], len(FONT_SIZE)) - 1] for n in bfs}
width_of = {
    n: len(label_of[n]) * font_of[n] * CHAR_EM * (BOLD_WIDEN if depth[n] == 1 else 1) / 72 + 2 * LABEL_PAD for n in bfs
}
center_half = len(label_of[root]) * CENTER_FONT * CHAR_EM * BOLD_WIDEN / 72 / 2 + 0.12

# x: each idea starts a short curve beyond the end of its parent's line
x_start, x_end = {}, {}
for node in bfs:
    origin = 0.0 if depth[node] == 1 else x_end[parent_of[node]]
    gap = center_half + BRANCH_GAP if depth[node] == 1 else BRANCH_GAP
    x_start[node] = origin + side[node] * gap
    x_end[node] = x_start[node] + side[node] * width_of[node]

# y: leaves in reading order on each side, one empty slot between main branches; parents centre on their children
usable_h = CANVAS_H - 0.7
y_of = {}
for s in (1, -1):
    slots, stack = [], [m for m in reversed(mains) if side[m] == s]
    while stack:
        node = stack.pop()
        if depth[node] == 1 and slots:
            slots.append(None)
        if not children[node]:
            slots.append(node)
        stack.extend(reversed(children[node]))
    step = usable_h / max(len(slots) - 1, 1)
    top = step * (len(slots) - 1) / 2
    for k, node in enumerate(slots):
        if node is not None:
            y_of[node] = top - k * step
for node in reversed(bfs):
    if children[node]:
        y_of[node] = (y_of[children[node][0]] + y_of[children[node][-1]]) / 2

# Each idea's path: a smooth S-curve from its parent's line end, then its own line under the label
t = np.linspace(0, 1, 40)
paths = []
for node in bfs:
    x0, y0 = (0.0, 0.0) if depth[node] == 1 else (x_end[parent_of[node]], y_of[parent_of[node]])
    x1, y1 = x_start[node], y_of[node]
    bend = 3 * t**2 - 2 * t**3
    curve_x = np.append(x0 + (x1 - x0) * t, x_end[node])
    curve_y = np.append(y0 + (y1 - y0) * bend, y1)
    paths.append(
        pd.DataFrame(
            {
                "x": curve_x,
                "y": curve_y,
                "edge": node,
                "color": color[node],
                "size": LINE_SIZE[min(depth[node], len(LINE_SIZE)) - 1],
            }
        )
    )
edges = pd.concat(paths, ignore_index=True)

# A map wider than the canvas is scaled down as a whole: text shrinks with the lines it sits on
half_w = max(CANVAS_W / 2 - 0.1, max(abs(v) for v in x_end.values()) + 0.15)
half_h = half_w * (usable_h + 0.2) / (CANVAS_W - 0.2)
fit = (CANVAS_W / 2 - 0.1) / half_w

labels = pd.DataFrame(
    {
        "x": [x_start[n] + side[n] * LABEL_PAD for n in bfs],
        "y": [y_of[n] + 0.03 for n in bfs],
        "text": [label_of[n] for n in bfs],
        "size": [font_of[n] * fit for n in bfs],
        "side": [side[n] for n in bfs],
        "main": [depth[n] == 1 for n in bfs],
    }
)
center = pd.DataFrame({"x": [0.0], "y": [0.0], "text": [label_of[root]]})

plot = (
    ggplot()
    + geom_path(edges, aes(x="x", y="y", group="edge", color="color", size="size"), lineend="round", linejoin="round")
    + geom_text(
        labels[(labels["side"] > 0) & labels["main"]],
        aes(x="x", y="y", label="text", size="size"),
        color=INK,
        ha="left",
        va="bottom",
        fontweight="bold",
    )
    + geom_text(
        labels[(labels["side"] > 0) & ~labels["main"]],
        aes(x="x", y="y", label="text", size="size"),
        color=INK,
        ha="left",
        va="bottom",
    )
    + geom_text(
        labels[(labels["side"] < 0) & labels["main"]],
        aes(x="x", y="y", label="text", size="size"),
        color=INK,
        ha="right",
        va="bottom",
        fontweight="bold",
    )
    + geom_text(
        labels[(labels["side"] < 0) & ~labels["main"]],
        aes(x="x", y="y", label="text", size="size"),
        color=INK,
        ha="right",
        va="bottom",
    )
    + geom_label(
        center,
        aes(x="x", y="y", label="text"),
        fill=INK,
        color=PAGE_BG,
        size=CENTER_FONT * fit,
        fontweight="bold",
        label_padding=0.6,
        label_r=0.5,
        label_size=0,
    )
    + scale_color_identity()
    + scale_size_identity()
    + scale_x_continuous(limits=(-half_w, half_w), expand=(0, 0))
    + scale_y_continuous(limits=(-half_h, half_h), expand=(0, 0))
    + coord_fixed(ratio=1)
    + labs(title="mindmap-basic · python · plotnine · anyplot.ai")
    + theme_void()
    + theme(
        figure_size=(CANVAS_W, CANVAS_H),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, ha="center", margin={"b": 6}),
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=CANVAS_W, height=CANVAS_H, units="in", verbose=False)
