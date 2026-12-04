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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NODE_BASE_R = 12  # dot radius of a node without connections
NODE_R_PER_DEGREE = 5  # extra radius per connection
LAYOUT_W, LAYOUT_H = 16, 9  # layout coordinate box, matches the 16:9 canvas

# Columns: set these to your table's column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
np.random.seed(42)
people = {
    "Close Friends": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Coworkers": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Neighbors": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "College Friends": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
group_of = {name: group for group, names in people.items() for name in names}
friendships = [
    # Within the first circle
    ("Alice", "Bob"),
    ("Alice", "Carol"),
    ("Bob", "Carol"),
    ("Bob", "David"),
    ("Carol", "Eve"),
    ("David", "Eve"),
    # Within the second circle
    ("Frank", "Grace"),
    ("Frank", "Henry"),
    ("Grace", "Ivy"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Ivy", "Jack"),
    # Within the third circle
    ("Kate", "Leo"),
    ("Kate", "Mia"),
    ("Leo", "Noah"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Noah", "Olivia"),
    # Within the fourth circle
    ("Paul", "Quinn"),
    ("Paul", "Ryan"),
    ("Quinn", "Sara"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    # Bridges between circles
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(friendships, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot: nodes, degrees and the layout are derived from df
node_group = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["node", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["node", "group"], axis=1),
    ]
).drop_duplicates("node")
names = node_group["node"].tolist()
groups = node_group["group"].drop_duplicates().tolist()
index = {name: i for i, name in enumerate(names)}
edges = [(index[s], index[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
degrees = np.bincount(np.array(edges).ravel(), minlength=len(names))

# Spring layout (Fruchterman-Reingold), started from one cluster per group
n = len(names)
angles = 2 * np.pi * np.arange(len(groups)) / len(groups) + np.pi / 4
group_centers = {g: 0.55 * np.array([np.cos(a), np.sin(a)]) for g, a in zip(groups, angles, strict=True)}
positions = np.array([group_centers[g] + np.random.rand(2) * 0.25 - 0.125 for g in node_group["group"]])

k = 0.35  # optimal distance between nodes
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

    # Attractive forces along edges
    for src, tgt in edges:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist) * 1.2
        displacement[src] -= force
        displacement[tgt] += force

    # Apply displacement with cooling
    cooling = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.08 * cooling)

# Normalize to the unit square, then stretch to fill the 16:9 canvas with a margin
span = positions.max(axis=0) - positions.min(axis=0) + 1e-6
unit = (positions - positions.min(axis=0)) / span
margin_x, margin_y = LAYOUT_W * 0.125, LAYOUT_H * 0.033
pos = unit * np.array([LAYOUT_W - 2 * margin_x, LAYOUT_H - 2 * margin_y]) + np.array([margin_x, margin_y])

# Style: theme-adaptive chrome; the first color is the edge series, then one per group
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK_MUTED, *IMPRINT_PALETTE),
    # pygal picks black/white per series for label text from the series color,
    # which puts near-black text on the dark page; force the ink token instead.
    value_colors=(INK,) * (len(groups) + 1),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    # Also the pixel offset of a node's name from the node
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
    x_title="Node size = number of connections",
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=True,
    dots_size=NODE_BASE_R,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(groups) + 1,
    range=(0, LAYOUT_H),
    xrange=(0, LAYOUT_W),
    print_labels=True,
    print_values=False,
    allow_interruptions=True,
)

# Edges: one series, a None between segments so unrelated points are not joined
edge_points = []
for src, tgt in edges:
    edge_points += [tuple(pos[src]), tuple(pos[tgt]), None]
chart.add(
    "Friendship", edge_points, stroke=True, show_dots=False, fill=False, stroke_style={"width": 2.5, "linecap": "round"}
)

# Nodes by group; dot radius scales with degree
for group in groups:
    node_points = [
        {
            "value": tuple(pos[index[name]]),
            "label": name,
            "node": {"r": NODE_BASE_R + int(degrees[index[name]]) * NODE_R_PER_DEGREE},
        }
        for name in node_group.loc[node_group["group"] == group, "node"]
    ]
    chart.add(group, node_points, stroke=False)

# Save
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
