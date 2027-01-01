"""anyplot.ai
network-directed: Directed Network Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

# Ensure we import the installed pygal, not this file
import site
import sys


sys.path.insert(0, site.getsitepackages()[0])

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per node in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source module"  # role: source
TARGET = "Target module"  # role: target

# Data: software module dependencies, one row per directed edge (source imports target)
df = pd.DataFrame(
    {
        SOURCE: [
            "api",
            "api",
            "auth",
            "cache",
            "frontend",
            "frontend",
            "worker",
            "worker",
            "queue",
            "monitoring",
            "monitoring",
        ],
        TARGET: [
            "auth",
            "database",
            "cache",
            "database",
            "api",
            "auth",
            "database",
            "queue",
            "cache",
            "api",
            "database",
        ],
    }
)

# Plot: layout and geometry derived from df
nodes = sorted(set(df[SOURCE]) | set(df[TARGET]))
node_idx = {node: i for i, node in enumerate(nodes)}
n_nodes = len(nodes)
edges = list(zip(df[SOURCE], df[TARGET], strict=True))

# Force-directed layout with numpy
rng = np.random.default_rng(42)
pos = rng.normal(size=(n_nodes, 2)) * 50
for _ in range(200):
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.linalg.norm(delta, axis=2) + 0.1
    forces = (delta / dist[..., None] ** 2).sum(axis=1) * 400
    for src, dst in edges:
        i, j = node_idx[src], node_idx[dst]
        pull = (pos[j] - pos[i]) * 0.05
        forces[i] += pull
        forces[j] -= pull
    pos += np.clip(forces * 0.1, -5, 5)

# Scale into pixel-like canvas units (1 unit is about 1 px of the 3200 x 1800 canvas)
CANVAS_W, CANVAS_H = 3200, 1800
MARGIN_LEFT, MARGIN_RIGHT = 180, 100
PAD_X, PAD_Y = 330, 260
span = pos.max(axis=0) - pos.min(axis=0) + 1e-8
pos = (pos - pos.min(axis=0)) / span
pos = pos * [CANVAS_W - 2 * PAD_X, CANVAS_H - 2 * PAD_Y] + [PAD_X, PAD_Y]
xy = {node: pos[node_idx[node]] for node in nodes}

NODE_RADIUS = 44
ARROW_LEN = 90
ARROW_SPREAD = 0.42  # half-angle of the arrowhead in radians

# Edge tone: muted ink blended toward the page so edges stay lighter than nodes
edge_rgb = np.array([int(INK_MUTED[k : k + 2], 16) for k in (1, 3, 5)])
bg_rgb = np.array([int(PAGE_BG[k : k + 2], 16) for k in (1, 3, 5)])
r, g, b = (0.6 * edge_rgb + 0.4 * bg_rgb).astype(int)
EDGE_COLOR = f"#{r:02X}{g:02X}{b:02X}"

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple([EDGE_COLOR] * (2 * len(edges)) + [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_nodes)]),
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=tuple([INK] * (2 * len(edges) + n_nodes)),
    tooltip_font_size=44,
    stroke_width=4,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    title="network-directed · python · pygal · anyplot.ai",
    print_labels=True,
    print_values=False,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=n_nodes,
    legend_box_size=34,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, CANVAS_W),
    range=(0, CANVAS_H),
    margin=0,
    margin_left=MARGIN_LEFT,
    margin_right=MARGIN_RIGHT,
    style=style,
    explicit_size=True,
    css=[
        "file://style.css",
        "file://graph.css",
        # the legend only names the nodes: a click on it must not hide a node and its arrows
        "inline:.legends { pointer-events: none; }",
    ],
)

# Edges as lines that stop at the border of the target node
strokes = []  # every edge and arrowhead wing as (start, end), for the label placement below
for source, target in edges:
    p, q = xy[source], xy[target]
    u = (q - p) / np.linalg.norm(q - p)
    start = p + u * NODE_RADIUS
    tip = q - u * (NODE_RADIUS + 4)
    strokes.append((start, tip))
    chart.add(None, [tuple(start), tuple(tip)], stroke_style={"width": 7}, show_dots=False)

# Open arrowheads (one consistent style), tip touching the target's border
for source, target in edges:
    p, q = xy[source], xy[target]
    u = (q - p) / np.linalg.norm(q - p)
    tip = q - u * (NODE_RADIUS + 4)
    wings = []
    for sign in (1, -1):
        a = sign * ARROW_SPREAD
        rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        wings.append(tuple(tip - (rot @ u) * ARROW_LEN))
        strokes.append((np.array(wings[-1]), tip))
    chart.add(None, [wings[0], tuple(tip), wings[1]], stroke_style={"width": 10, "linejoin": "round"}, show_dots=False)

# Label placement in plot pixels (y up): pygal prints a point's label one font size right of the point with
# its baseline 4/3 font sizes below, so each name rides on an anchor point placed where its text box stays
# clear of every edge, arrowhead, node and earlier label. pygal's own lower-right slot is tried first, then
# 16 slots around the node; when none is clear, the clearest wins.
CANVAS = np.array([CANVAS_W, CANVAS_H])
# pygal's plot area is the canvas less the side margins, the title band and the legend band; the legend band
# reserves 1.5 rows for every legend_at_bottom_columns series beyond the first row, unlabelled edges included
legend_rows = (2 * len(edges) + n_nodes) // chart.config.legend_at_bottom_columns
legend_band = chart.config.spacing + style.legend_font_size * (1 + 1.5 * (legend_rows - 1))
title_band = chart.config.spacing + style.title_font_size
PLOT_PX = np.array([CANVAS_W - MARGIN_LEFT - MARGIN_RIGHT, CANVAS_H - title_band - legend_band])
PX = PLOT_PX / (1.04 * CANVAS)  # pixels per data unit: pygal pads the axis range by 2 % on each side
ORIGIN = -0.02 * CANVAS  # the data point at the plot area's lower-left corner
LABEL_SIZE = 44  # value_font_size, which also sets pygal's label offset
LABEL_GAP = 12  # pixels between a node's border and its label
LABEL_CLEAR = 8  # pixels a label keeps from strokes, nodes and other labels before a later slot is tried
STROKE_HALF = 5  # half the width of the widest stroke, the arrowhead wings
bounds_lo, bounds_hi = np.array([-MARGIN_LEFT, 0]), PLOT_PX + [MARGIN_RIGHT, 0]  # side margins yes, title/legend no
t = np.linspace(0, 1, 400)[:, None]
stroke_px = np.vstack([(a + t * (b - a) - ORIGIN) * PX for a, b in strokes])
node_px = {node: (xy[node] - ORIGIN) * PX for node in nodes}
angles = np.linspace(0, 2 * np.pi, 16, endpoint=False)
slots = np.column_stack([np.cos(angles), np.sin(angles)])
placed = []  # (centre, half size) of every label placed so far
anchors = {}
for node in nodes:
    c = node_px[node]
    text_half = np.array([0.3 * LABEL_SIZE * len(node), 0.5 * LABEL_SIZE])  # monospace glyphs are 0.6 em wide
    half = text_half + 4  # 4 px of padding around the text
    # the text box's centre sits a quarter font size above pygal's baseline
    box_from_anchor = np.array([LABEL_SIZE + text_half[0], -LABEL_SIZE * 4 / 3 + LABEL_SIZE / 4])
    centres = [c + box_from_anchor] + [c + u * (NODE_RADIUS + LABEL_GAP) + half * u / np.abs(u).max() for u in slots]
    clearances = []
    for centre in centres:
        gaps = [np.linalg.norm(np.maximum(np.abs(stroke_px - centre) - half, 0), axis=1).min() - STROKE_HALF]
        gaps += [
            np.linalg.norm(np.maximum(np.abs(node_px[other] - centre) - half, 0)) - NODE_RADIUS
            for other in nodes
            if other != node
        ]
        gaps += [np.linalg.norm(np.maximum(np.abs(pc - centre) - half - ph, 0)) for pc, ph in placed]
        gaps += [*(centre - half - bounds_lo), *(bounds_hi - centre - half)]
        clearances.append(min(gaps))
    best = int(np.argmax(np.minimum(clearances, LABEL_CLEAR)))
    placed.append((centres[best], half))
    anchors[node] = (centres[best] - box_from_anchor) / PX + ORIGIN

# Hover text of a node: the modules it imports and the modules that import it, a line left out when empty
imports = {node: sorted(df.loc[df[SOURCE] == node, TARGET]) for node in nodes}
imported_by = {node: sorted(df.loc[df[TARGET] == node, SOURCE]) for node in nodes}
hover = {
    node: "\n".join(
        f"{verb} {', '.join(names)}"
        for verb, names in (("imports", imports[node]), ("imported by", imported_by[node]))
        if names
    )
    for node in nodes
}

# Nodes as dots; each name is the label of a radius-0 anchor point in the node's own series
for node in nodes:
    x, y = xy[node]
    lx, ly = anchors[node]
    chart.add(
        node,
        [{"value": (float(x), float(y))}, {"value": (float(lx), float(ly)), "label": node, "node": {"r": 0}}],
        stroke=False,
        dots_size=NODE_RADIUS,
        formatter=lambda _, text=hover[node]: text,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
