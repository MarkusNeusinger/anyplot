"""anyplot.ai
network-basic: Basic Network Graph
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os
import sys


# Script filename shadows the installed `pygal` package when run as `python pygal.py`;
# dropping the script directory from sys.path lets the real package resolve.
sys.path.pop(0)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
X_SPAN = 16  # plot area width in layout units (16:9 canvas)
Y_SPAN = 9  # plot area height in layout units
NODE_BASE_R = 12
NODE_R_PER_DEGREE = 5

NODE = "Person"  # role: nodes
LABEL = "Name"  # role: extra
GROUP = "Community"  # role: extra
SOURCE = "From"  # role: edges
TARGET = "To"  # role: extra

# Data: replace this block with your own tables, for example
# df = pd.read_csv("edges.csv") and nodes = pd.read_csv("people.csv")
np.random.seed(42)
nodes = pd.DataFrame(
    {
        NODE: range(20),
        LABEL: [
            "Alice",
            "Bob",
            "Carol",
            "David",
            "Eve",
            "Frank",
            "Grace",
            "Henry",
            "Ivy",
            "Jack",
            "Kate",
            "Leo",
            "Mia",
            "Noah",
            "Olivia",
            "Paul",
            "Quinn",
            "Ryan",
            "Sara",
            "Tom",
        ],
        GROUP: ["Close Friends"] * 5 + ["Coworkers"] * 5 + ["Neighbors"] * 5 + ["College Friends"] * 5,
    }
)
# Friendship connections: four rings inside the communities, then the bridges between them
df = pd.DataFrame(
    [
        (0, 1),
        (0, 2),
        (1, 2),
        (1, 3),
        (2, 4),
        (3, 4),
        (5, 6),
        (5, 7),
        (6, 8),
        (7, 8),
        (7, 9),
        (8, 9),
        (10, 11),
        (10, 12),
        (11, 13),
        (12, 13),
        (12, 14),
        (13, 14),
        (15, 16),
        (15, 17),
        (16, 18),
        (17, 18),
        (17, 19),
        (18, 19),
        (0, 5),
        (4, 10),
        (9, 15),
        (14, 19),
        (2, 6),
        (8, 11),
        (13, 16),
    ],
    columns=[SOURCE, TARGET],
)

# Plot
groups = list(dict.fromkeys(nodes[GROUP]))
node_group = dict(zip(nodes[NODE], nodes[GROUP], strict=True))
n = len(nodes)
edges = list(zip(df[SOURCE], df[TARGET], strict=True))
node_ids = list(nodes[NODE])
index_of = {node_id: i for i, node_id in enumerate(node_ids)}

# Spring layout (force-directed): start each community in its own quadrant
corners = [(-0.4, 0.4), (0.4, 0.4), (-0.4, -0.4), (0.4, -0.4)]
positions = np.zeros((n, 2))
for i, node_id in enumerate(node_ids):
    cx, cy = corners[groups.index(node_group[node_id]) % len(corners)]
    positions[i] = [cx + np.random.rand() * 0.25 - 0.125, cy + np.random.rand() * 0.25 - 0.125]

k = 0.35  # optimal distance parameter, small for tight clusters

for iteration in range(200):
    displacement = np.zeros((n, 2))

    # Repulsive forces between all node pairs
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force

    # Attractive forces along edges, strong to keep communities tight
    for src, tgt in edges:
        diff = positions[index_of[src]] - positions[index_of[tgt]]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist) * 1.2
        displacement[index_of[src]] -= force
        displacement[index_of[tgt]] += force

    # Apply displacement with cooling
    cooling = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.08 * cooling)

# Normalize to [0, 1], then stretch anisotropically to fill the 16:9 canvas
# (equal x/y ranges left the left and right thirds empty)
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6)
positions[:, 0] = positions[:, 0] * (X_SPAN * 0.75) + X_SPAN * 0.125
positions[:, 1] = positions[:, 1] * (Y_SPAN * 0.9333333333) + Y_SPAN * (0.3 / 9)
pos = {node_id: positions[i] for i, node_id in enumerate(node_ids)}

# Node degree encodes connection count as dot radius
degrees = pd.concat([df[SOURCE], df[TARGET]]).value_counts()

# Theme-adaptive chrome, Imprint data colors. Two edge series come first
# (their colors are the muted ink token), then one color per community.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_MUTED, INK_MUTED) + IMPRINT_PALETTE[: len(groups)],
    # pygal picks black or white per series for value/label text by series
    # brightness, which puts near-black text on the dark page; force the ink token.
    value_colors=(INK,) * (len(groups) + 2),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    # Also sets the label's pixel offset from its node, so it stays large
    # enough to clear the biggest (degree-scaled) nodes.
    value_font_size=40,
    value_label_font_size=32,
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="network-basic · python · pygal · anyplot.ai",
    show_legend=True,
    x_title="",
    y_title="",
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=True,
    dots_size=NODE_BASE_R,
    stroke_style={"width": 2, "linecap": "butt"},
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups),
    range=(0, Y_SPAN),
    xrange=(0, X_SPAN),
    print_labels=True,
    print_values=False,
)

# Two edge series: links inside a community (solid) and bridges between
# communities (dashed, thinner). A None point breaks the line between edges.
intra_points = []
bridge_points = []
for src, tgt in edges:
    target = intra_points if node_group[src] == node_group[tgt] else bridge_points
    target.extend([tuple(pos[src]), tuple(pos[tgt]), None])

# A None title keeps the edge series out of the legend
chart.add(None, intra_points, stroke=True, show_dots=False, fill=False, stroke_style={"width": 2.5, "linecap": "round"})
chart.add(
    None,
    bridge_points,
    stroke=True,
    show_dots=False,
    fill=False,
    stroke_style={"width": 1.6, "linecap": "round", "dasharray": "10, 8"},
)

# One node series per community, dot radius scaled by degree
for group_name in groups:
    members = nodes[nodes[GROUP] == group_name]
    node_points = []
    for node_id, name in zip(members[NODE], members[LABEL], strict=True):
        x, y = pos[node_id]
        radius = NODE_BASE_R + degrees.get(node_id, 0) * NODE_R_PER_DEGREE
        node_points.append({"value": (x, y), "label": name, "node": {"r": radius}})
    chart.add(group_name, node_points, stroke=False)

# Save themed outputs
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
