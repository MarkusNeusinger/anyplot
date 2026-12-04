"""anyplot.ai
network-directed: Directed Network Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
SOURCE_GROUP = "Source layer"  # role: source_group
TARGET_GROUP = "Target layer"  # role: target_group

# Data: software module dependencies, one row per directed edge (source imports target)
_edges = [
    ("frontend", "interface", "api", "interface"),
    ("frontend", "interface", "auth", "services"),
    ("api", "interface", "auth", "services"),
    ("api", "interface", "database", "data"),
    ("api", "interface", "logging", "shared"),
    ("auth", "services", "cache", "data"),
    ("auth", "services", "logging", "shared"),
    ("cache", "data", "database", "data"),
    ("cache", "data", "config", "shared"),
    ("worker", "services", "database", "data"),
    ("worker", "services", "queue", "data"),
    ("worker", "services", "config", "shared"),
    ("queue", "data", "cache", "data"),
    ("monitoring", "services", "api", "interface"),
    ("monitoring", "services", "database", "data"),
    ("monitoring", "services", "logging", "shared"),
    ("database", "data", "logging", "shared"),
]
df = pd.DataFrame(_edges, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP])

# Plot: layout and geometry derived from df
nodes = sorted(set(df[SOURCE]) | set(df[TARGET]))
node_idx = {node: i for i, node in enumerate(nodes)}
n_nodes = len(nodes)
edges = list(zip(df[SOURCE], df[TARGET], strict=True))
node_group = dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)) | dict(zip(df[TARGET], df[TARGET_GROUP], strict=True))
groups = list(dict.fromkeys(node_group[node] for node in nodes))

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
MARGIN_L, MARGIN_R = 180, 100
# Plot area pygal leaves under the title and above the legend, in canvas pixels
PLOT_W, PLOT_H = CANVAS_W - MARGIN_L - MARGIN_R, 1606
PAD_X, PAD_Y = 150, 120
span = pos.max(axis=0) - pos.min(axis=0) + 1e-8
pos = (pos - pos.min(axis=0)) / span
pos = pos * [PLOT_W - 2 * PAD_X, PLOT_H - 2 * PAD_Y] + [PAD_X, PAD_Y]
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
    colors=tuple([EDGE_COLOR] * 2 + [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(groups))]),
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=tuple([INK] * (2 + len(groups))),
    tooltip_font_size=36,
    stroke_width=4,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    title="network-directed · python · pygal · anyplot.ai",
    print_labels=True,
    allow_interruptions=True,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups),
    legend_box_size=34,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    margin=0,
    margin_bottom=70,
    margin_left=MARGIN_L,
    margin_right=MARGIN_R,
    style=style,
    explicit_size=True,
)

# Edges as lines that stop at the border of the target node; None breaks the line between edges
edge_points, arrow_points = [], []
for source, target in edges:
    p, q = xy[source], xy[target]
    u = (q - p) / np.linalg.norm(q - p)
    start = p + u * NODE_RADIUS
    tip = q - u * (NODE_RADIUS + 4)
    edge_points += [tuple(start), tuple(tip), None]
    # Open arrowhead (one consistent style), tip touching the target's border
    wings = []
    for sign in (1, -1):
        a = sign * ARROW_SPREAD
        rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        wings.append(tuple(tip - (rot @ u) * ARROW_LEN))
    arrow_points += [wings[0], tuple(tip), wings[1], None]
chart.add(None, edge_points[:-1], stroke_style={"width": 7}, show_dots=False)
chart.add(None, arrow_points[:-1], stroke_style={"width": 10, "linejoin": "round"}, show_dots=False)

# Nodes as dots, one series per layer, each dot labelled with its module name
for group in groups:
    members = [
        {"value": (float(xy[node][0]), float(xy[node][1])), "label": node}
        for node in nodes
        if node_group[node] == group
    ]
    chart.add(group, members, stroke=False, dots_size=NODE_RADIUS)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
