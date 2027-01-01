"""anyplot.ai
network-basic: Basic Network Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import re
import sys


# This script is named like the package; drop its own directory from sys.path so `import pygal` finds the real one.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
circles = {
    "Close Friends": ["Maya", "Theo", "Priya", "Jonas", "Lena"],
    "Coworkers": ["Omar", "Sofia", "Kenji", "Hannah", "Diego"],
    "Neighbors": ["Ines", "Raj", "Clara", "Felix", "Zoe"],
    "College Friends": ["Nadia", "Liam", "Yuki", "Marco", "Elena"],
}
circle_of = {person: circle for circle, people in circles.items() for person in people}
friendships = [
    # inside Close Friends
    ("Maya", "Theo"),
    ("Maya", "Priya"),
    ("Theo", "Priya"),
    ("Theo", "Jonas"),
    ("Priya", "Lena"),
    ("Jonas", "Lena"),
    # inside Coworkers
    ("Omar", "Sofia"),
    ("Omar", "Kenji"),
    ("Sofia", "Hannah"),
    ("Kenji", "Hannah"),
    ("Kenji", "Diego"),
    ("Hannah", "Diego"),
    # inside Neighbors
    ("Ines", "Raj"),
    ("Ines", "Clara"),
    ("Raj", "Felix"),
    ("Clara", "Felix"),
    ("Clara", "Zoe"),
    ("Felix", "Zoe"),
    # inside College Friends
    ("Nadia", "Liam"),
    ("Nadia", "Yuki"),
    ("Liam", "Marco"),
    ("Yuki", "Marco"),
    ("Yuki", "Elena"),
    ("Marco", "Elena"),
    # between circles
    ("Maya", "Omar"),
    ("Lena", "Ines"),
    ("Diego", "Nadia"),
    ("Zoe", "Elena"),
    ("Priya", "Sofia"),
    ("Hannah", "Raj"),
    ("Felix", "Liam"),
]
df = pd.DataFrame(
    {
        SOURCE: [a for a, _ in friendships],
        TARGET: [b for _, b in friendships],
        SOURCE_GROUP: [circle_of[a] for a, _ in friendships],
        TARGET_GROUP: [circle_of[b] for _, b in friendships],
    }
)

# Plot: nodes, groups and positions are all derived from the edge list
ends = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["name", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["name", "group"], axis=1),
    ]
)
nodes = ends.drop_duplicates("name").reset_index(drop=True)
groups = list(dict.fromkeys(nodes["group"]))
index = {name: i for i, name in enumerate(nodes["name"])}
edges = [(index[a], index[b]) for a, b in zip(df[SOURCE], df[TARGET], strict=True)]
n = len(nodes)

# Fruchterman-Reingold spring layout, starting from one cluster per group around a circle
rng = np.random.default_rng(100)
angles = 2 * np.pi * (np.arange(len(groups)) + 0.5) / len(groups)
centers = 0.5 * np.column_stack([np.cos(angles), np.sin(angles)])
positions = np.array([centers[groups.index(g)] for g in nodes["group"]]) + rng.uniform(-0.12, 0.12, (n, 2))
k = 0.35
steps = 200
for step in range(steps):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = ((k * k / dist**2)[:, :, None] * diff).sum(axis=1)
    for src, tgt in edges:
        pull = (dist[src, tgt] / k) * 1.2 * diff[src, tgt]
        displacement[src] -= pull
        displacement[tgt] += pull
    length = np.maximum(np.linalg.norm(displacement, axis=1), 1e-9)
    positions += displacement / length[:, None] * np.minimum(length, 0.08 * (1 - step / steps))[:, None]

# Stretch to the 16:9 canvas domain, leaving room on the right for names
span = positions.max(axis=0) - positions.min(axis=0)
unit = (positions - positions.min(axis=0)) / span
xs = unit[:, 0] * 12.0 + 1.5
ys = unit[:, 1] * 7.6 + 0.7

# Style: theme chrome, edges first (muted), then one Imprint color per group
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(INK_MUTED, *IMPRINT_PALETTE),
    # pygal picks black or white per series for value text; force the theme ink instead
    value_colors=(INK,) * (len(IMPRINT_PALETTE) + 1),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    # also sets the offset of a name from its node
    value_font_size=40,
    value_label_font_size=34,
    stroke_width=2.5,
    opacity=1,
    opacity_hover=1,
)

DOT_RADIUS = 22
LABEL_FONT = 34
chart_options = {
    "width": 3200,
    "height": 1800,
    "style": custom_style,
    "title": "network-basic · python · pygal · anyplot.ai",
    "show_legend": True,
    "show_x_guides": False,
    "show_y_guides": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "stroke": True,
    "allow_interruptions": True,
    "dots_size": DOT_RADIUS,
    "legend_at_bottom": True,
    "legend_at_bottom_columns": len(groups),
    "range": (0, 9),
    "xrange": (0, 16),
    "print_labels": True,
    "print_values": False,
}

# One thin muted series holds every edge; None breaks the line between edges
edge_points = []
for src, tgt in edges:
    edge_points += [(xs[src], ys[src]), (xs[tgt], ys[tgt]), None]
edge_style = {"show_dots": False, "fill": False, "stroke_style": {"width": 2.5, "linecap": "round"}}
members_of = {group: [i for i in range(n) if nodes["group"][i] == group] for group in groups}

# A probe chart with the same layout gives the data-to-pixel mapping of the plot area
probe = pygal.XY(**chart_options)
probe.add(None, edge_points, **edge_style)
for group in groups:
    probe.add(group, [(xs[i], ys[i]) for i in members_of[group]], stroke=False)
dot_px = np.array(
    re.findall(r'<circle[^>]*cx="([\d.]+)" cy="([\d.]+)"[^>]*class="dot', probe.render().decode()), dtype=float
)
order = [i for group in groups for i in members_of[group]]
fit_x = np.polyfit(xs[order], dot_px[:, 0], 1)
fit_y = np.polyfit(ys[order], dot_px[:, 1], 1)
node_px = np.column_stack([np.polyval(fit_x, xs), np.polyval(fit_y, ys)])

# Place every name beside its own node, on a side free of edges, other nodes and other names
edge_samples = np.concatenate(
    [node_px[s] + np.linspace(0, 1, 60)[:, None] * (node_px[t] - node_px[s]) for s, t in edges]
)
directions = [(1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1)]
pad = 8
label_boxes = []
label_px = []
for i in range(n):
    half = np.array([0.30 * LABEL_FONT * len(nodes["name"][i]) + 4, 0.38 * LABEL_FONT])
    best = None
    for gap in (12, 26, 44):
        for dx, dy in directions:
            center = node_px[i] + np.array([dx, dy]) * (DOT_RADIUS + gap + half)
            lo, hi = center - half - pad, center + half + pad
            inside = (edge_samples >= lo) & (edge_samples <= hi)
            edge_hits = int(inside.all(axis=1).sum())
            nearest = np.clip(node_px, lo, hi)
            node_hits = int((np.linalg.norm(node_px - nearest, axis=1) < DOT_RADIUS + pad).sum())
            box_hits = sum(bool(np.all(lo < b_hi) and np.all(b_lo < hi)) for b_lo, b_hi in label_boxes)
            off_canvas = bool(np.any(lo < [30, 110]) or np.any(hi > [3170, 1560]))
            cost = edge_hits + 1000 * (node_hits + box_hits + off_canvas)
            if best is None or cost < best[0]:
                best = (cost, center, half)
        if best[0] == 0:
            break
    label_boxes.append((best[1] - best[2] - pad, best[1] + best[2] + pad))
    label_px.append(best[1])

# pygal writes a name at a fixed offset from its dot: so an unseen dot of the same group carries it to its place
name_half_width = np.array([0.30 * LABEL_FONT * len(name) + 4 for name in nodes["name"]])
value_font = custom_style.value_font_size
label_dots = np.column_stack(
    [
        np.array(label_px)[:, 0] - name_half_width - value_font,
        np.array(label_px)[:, 1] - value_font - value_font / 3 + 0.35 * LABEL_FONT,
    ]
)
label_xy = np.column_stack([(label_dots[:, 0] - fit_x[1]) / fit_x[0], (label_dots[:, 1] - fit_y[1]) / fit_y[0]])
degree = pd.concat([df[SOURCE], df[TARGET]]).value_counts()

chart = pygal.XY(**chart_options)
chart.add(None, edge_points, **edge_style)

# One series of dots per group: the nodes answer the hover with name and connections, the unseen dots carry the names
for group in groups:
    points = [
        {
            "value": (xs[i], ys[i]),
            "formatter": lambda _, text=f"{nodes['name'][i]}: {degree[nodes['name'][i]]} connections": text,
        }
        for i in members_of[group]
    ]
    points += [{"value": tuple(label_xy[i]), "label": nodes["name"][i], "node": {"r": 0}} for i in members_of[group]]
    chart.add(group, points, stroke=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
