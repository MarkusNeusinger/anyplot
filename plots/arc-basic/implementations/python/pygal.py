""" anyplot.ai
arc-basic: Basic Arc Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: 84/100 | Created: 2026-12-03
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per weight tier, strongest tier first
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source word"  # role: source
TARGET = "Target word"  # role: target
WEIGHT = "Co-occurrence weight"  # role: weights
TIER = "Co-occurrence tier"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# The node order along the line is the order of the categories of SOURCE and TARGET.
nodes = ["science", "data", "research", "study", "analysis", "result", "method", "evidence", "theory", "review"]
edge_rows = [
    ("science", "research", 3),
    ("data", "analysis", 3),
    ("analysis", "result", 3),
    ("science", "analysis", 2),
    ("data", "result", 2),
    ("research", "method", 2),
    ("study", "method", 2),
    ("method", "evidence", 2),
    ("evidence", "theory", 2),
    ("research", "theory", 1),
    ("study", "result", 1),
    ("data", "theory", 1),
    ("science", "review", 1),  # long-range; "review" has only this edge
]
tier_names = {3: "Frequent co-occurrence", 2: "Moderate co-occurrence", 1: "Rare co-occurrence"}
df = pd.DataFrame(
    {
        SOURCE: pd.Categorical([s for s, _, _ in edge_rows], categories=nodes),
        TARGET: pd.Categorical([t for _, t, _ in edge_rows], categories=nodes),
        WEIGHT: [w for _, _, w in edge_rows],
        TIER: [tier_names[w] for _, _, w in edge_rows],
    }
)

# Plot: reads only df and the constants above
if isinstance(df[SOURCE].dtype, pd.CategoricalDtype) and isinstance(df[TARGET].dtype, pd.CategoricalDtype):
    node_pool = list(df[SOURCE].cat.categories) + list(df[TARGET].cat.categories)
else:
    node_pool = list(df[SOURCE].astype(object)) + list(df[TARGET].astype(object))
nodes = list(pd.unique(pd.Series(node_pool, dtype=object).dropna()))
n_nodes = len(nodes)
x_positions = np.arange(1, n_nodes + 1, dtype=float)
y_baseline = 0.12
node_index = {name: i for i, name in enumerate(nodes)}
src_idx = df[SOURCE].astype(object).map(node_index).to_numpy(dtype=int)
tgt_idx = df[TARGET].astype(object).map(node_index).to_numpy(dtype=int)
degrees = np.bincount(np.concatenate([src_idx, tgt_idx]), minlength=n_nodes)

# One palette position and one line width per weight tier, strongest first
levels = sorted(df[WEIGHT].unique(), reverse=True)
w_min, w_max = min(levels), max(levels)
tier_color = {w: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, w in enumerate(levels)}
tier_width = {w: round(5 + 21 * ((w - w_min) / (w_max - w_min) if w_max > w_min else 1)) for w in levels}
tier_label = df.groupby(WEIGHT)[TIER].first()

height_per_node = 0.4  # arc height per node of distance
max_distance = np.abs(src_idx - tgt_idx).max()
y_top = y_baseline + height_per_node * max_distance + 0.15

# Colors: legend entries, one per edge, then the node outline and fill (page color inside the ink ring)
colors = tuple([tier_color[w] for w in levels] + [tier_color[w] for w in df[WEIGHT]] + [INK, PAGE_BG])

title = "Word Co-occurrences · arc-basic · python · pygal · anyplot.ai"

edge_css = " ".join(
    f".serie-{len(levels) + k} .reactive {{stroke-width: {tier_width[w]}px !important;}}"
    for k, w in enumerate(df[WEIGHT])
)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=colors,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
    opacity=0.85,
    opacity_hover=1.0,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    fill=False,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(levels),
    legend_box_size=30,
    x_title="",
    y_title="",
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=True,
    show_y_labels=False,
    stroke=True,
    dots_size=0,
    stroke_style={"width": 5, "linecap": "round"},
    range=(0, y_top),
    xrange=(0, n_nodes + 1),
    x_labels=[{"value": float(x_positions[i]), "label": nodes[i]} for i in range(n_nodes)],
    x_label_rotation=0,
    margin_bottom=-230,
    truncate_label=-1,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.plot .background {{fill: {PAGE_BG}; stroke: none !important;}}",
        "inline:.axis .line {stroke: none !important;}",
        "inline:.axis .guides .line {stroke: none !important;}",
        "inline:.plot .axis {stroke: none !important;}",
        "inline:.series .line {fill: none !important;}",
        # Per-edge widths: pygal's generic .reactive width would otherwise win in the PNG
        f"inline:{edge_css}",
        # Hide every legend entry after the weight tiers
        f"inline:.legends > g:nth-child(n+{len(levels) + 1}) {{display: none !important;}}",
    ],
    js=[],
)


# Legend entries, strongest tier first (same order as the color assignment)
for w in levels:
    chart.add(
        tier_label[w], [None], stroke=True, show_dots=False, stroke_style={"width": tier_width[w], "linecap": "round"}
    )

# Arc series: semi-circle above the baseline, height proportional to node distance
arc_resolution = 50
for start_idx, end_idx, weight in zip(src_idx, tgt_idx, df[WEIGHT], strict=True):
    x_start, x_end = x_positions[start_idx], x_positions[end_idx]
    x_center = (x_start + x_end) / 2
    arc_radius = abs(x_end - x_start) / 2
    height = height_per_node * abs(end_idx - start_idx)

    arc_points = [
        {
            "value": (
                x_center - arc_radius * math.cos(math.pi * i / arc_resolution),
                y_baseline + height * math.sin(math.pi * i / arc_resolution),
            ),
            "label": f"{nodes[start_idx]} ↔ {nodes[end_idx]} | {tier_label[weight]} ({weight})",
        }
        for i in range(arc_resolution + 1)
    ]
    chart.add(
        "", arc_points, stroke=True, show_dots=False, stroke_style={"width": tier_width[weight], "linecap": "round"}
    )

# Nodes: a dark outline dot under a page-colored fill dot, equal size for every node
node_pts = [
    {"value": (float(x_positions[i]), y_baseline), "label": f"{nodes[i]} | {degrees[i]} connections"}
    for i in range(n_nodes)
]
chart.add("", node_pts, stroke=False, dots_size=48)
chart.add("", node_pts, stroke=False, dots_size=36)

# Save PNG and interactive HTML (HTML exposes per-edge and per-node tooltips on hover)
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
