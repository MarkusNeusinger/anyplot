"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Created: 2026-12-02
"""

import sys
from pathlib import Path


# Remove script directory from path to avoid name collision with pygal package
_script_dir = str(Path(__file__).parent)
sys.path = [p for p in sys.path if p != _script_dir]

import os  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme-adaptive tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first data series always #009E73
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
SOURCE = "Source protein"  # role: source
TARGET = "Target protein"  # role: target
MODULE = "Functional module"  # role: source_group
TARGET_MODULE = "Target module"  # role: target_group
BRIDGE = "Cross-module"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("interactions.csv")
# Protein-protein interaction network with three functional modules (nodes = proteins,
# edges = confirmed physical interactions from co-IP experiments). A protein without
# interactions is a row with an empty target.
np.random.seed(42)
module_names = ["Metabolism", "Signaling", "Gene Regulation"]
module_sizes = [15, 13, 10]
module_of = [name for name, size in zip(module_names, module_sizes, strict=True) for _ in range(size)]
bounds = np.cumsum([0, *module_sizes])
pairs = []
for lo, hi in zip(bounds[:-1], bounds[1:], strict=True):  # dense within functional groups
    for i in range(lo, hi):
        for j in range(i + 1, hi):
            if np.random.random() < 0.25:
                pairs.append((i, j, False))
# Sparse bridges: crosstalk between pathways
pairs += [(i, j, True) for i, j in [(0, 15), (5, 18), (10, 22), (15, 28), (20, 32), (25, 35), (3, 30)]]
linked = {p for pair in pairs for p in pair[:2]}
protein = [
    *[
        "PKM",
        "HK2",
        "LDHA",
        "PFKP",
        "G6PD",
        "ACLY",
        "FASN",
        "IDH1",
        "GAPDH",
        "ENO1",
        "PGK1",
        "TPI1",
        "ALDOA",
        "MDH2",
        "CS",
    ],
    *["EGFR", "GRB2", "SOS1", "KRAS", "BRAF", "MAP2K1", "MAPK1", "AKT1", "PIK3CA", "PTEN", "SRC", "STAT3", "JAK2"],
    *["TP53", "MYC", "RB1", "E2F1", "CDK2", "CCND1", "HDAC1", "EP300", "SMAD3", "JUN"],
]
rows = [(protein[i], protein[j], module_of[i], module_of[j], flag) for i, j, flag in pairs]
rows += [(protein[i], None, module_of[i], None, False) for i in range(len(module_of)) if i not in linked]
df = pd.DataFrame(rows, columns=[SOURCE, TARGET, MODULE, TARGET_MODULE, BRIDGE])

# Plot: nodes, degrees and the layout are derived from df
linked_rows = df[df[TARGET].notna()]
edges = [(s, t) for s, t in zip(linked_rows[SOURCE], linked_rows[TARGET], strict=True)]
bridge_edges = [e for e, flag in zip(edges, linked_rows[BRIDGE], strict=True) if flag]
module_by_node = dict(zip(df[SOURCE], df[MODULE], strict=True))
module_by_node.update(zip(linked_rows[TARGET], linked_rows[TARGET_MODULE], strict=True))
module_names = list(dict.fromkeys([*df[MODULE], *module_by_node.values()]))
node_ids = sorted(module_by_node)
n = len(node_ids)
nodes = [{"id": p, "module": module_names.index(module_by_node[p])} for p in node_ids]
index = {node["id"]: i for i, node in enumerate(nodes)}

# Force-directed layout (Fruchterman-Reingold) with a weak pull towards the centre
positions = np.random.rand(n, 2) * 2 - 1
k = 1.1
gravity = 1.2
iterations = 320

for iteration in range(iterations):
    displacement = -gravity * positions

    # Repulsive forces between all node pairs
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            repulsive_force = (k * k / dist) * (diff / dist)
            displacement[i] += repulsive_force
            displacement[j] -= repulsive_force

    # Attractive forces along edges
    for src, tgt in edges:
        diff = positions[index[src]] - positions[index[tgt]]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive_force = (dist * dist / k) * (diff / dist)
        displacement[index[src]] -= attractive_force
        displacement[index[tgt]] += attractive_force

    # Apply displacement with cooling schedule
    temperature = 1 - iteration / iterations
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.15 * temperature)

# Normalize positions onto the canvas with a margin on each side
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
span = 9
margin = 1.5
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * span + margin
pos = {node["id"]: positions[i] for i, node in enumerate(nodes)}

# Node degrees (for size encoding)
degrees = {node["id"]: 0 for node in nodes}
for src, tgt in edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Style — module series use Imprint positions 1-3; intra edges use INK_MUTED; bridge edges use Imprint[3]
module_colors = tuple(IMPRINT[i] for i in range(len(module_names)))
BRIDGE_COLOR = IMPRINT[3]  # #BD8233 amber — visually distinct cross-module connector
series_colors = (*module_colors, INK_MUTED, BRIDGE_COLOR)  # nodes first → Metabolism gets #009E73

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=series_colors,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_colors=(INK,) * 5,
    stroke_width=2.5,
    opacity=0.9,
    opacity_hover=1.0,
    tooltip_font_size=28,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="network-force-directed · python · pygal · anyplot.ai",
    show_legend=True,
    print_values=True,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=True,
    dots_size=18,
    stroke_style={"width": 2.5, "linecap": "round"},
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=24,
    x_title="Node size = number of interactions (degree)",
    margin=60,
    range=(0, span + 2 * margin),
    xrange=(0, span + 2 * margin),
)

# Node series added FIRST — Metabolism is series 0 and receives Imprint #009E73
min_radius, max_radius = 12, 35
max_degree = max(degrees.values())
hub_degree = max_degree  # only the best-connected proteins print a name
for mod_idx, mod_name in enumerate(module_names):
    mod_nodes = [node for node in nodes if node["module"] == mod_idx]
    node_points = []
    for node in mod_nodes:
        x, y = pos[node["id"]]
        degree = degrees[node["id"]]
        radius = min_radius + (max_radius - min_radius) * (degree / max_degree)
        label = f"{node['id']} | {degree} interactions"
        if degree >= hub_degree:
            label += " (Hub)"
        # Only hubs print their name beside the node; every node keeps its hover tooltip
        name = node["id"] if degree >= hub_degree else ""
        node_points.append(
            {"value": (x, y), "label": label, "node": {"r": round(radius, 1)}, "formatter": lambda _, name=name: name}
        )
    chart.add(mod_name, node_points, stroke=False)

# Build intra-module edge set for fast lookup
bridge_edge_set = set(map(tuple, bridge_edges))

# Intra-module edges (series 3) — uses INK_MUTED via colors position 3
intra_edge_points = []
for src, tgt in edges:
    if (src, tgt) not in bridge_edge_set and (tgt, src) not in bridge_edge_set:
        x1, y1 = pos[src]
        x2, y2 = pos[tgt]
        intra_edge_points.append((x1, y1))
        intra_edge_points.append((x2, y2))
        intra_edge_points.append(None)

chart.add("Interactions", intra_edge_points, stroke=True, show_dots=False, fill=False)

# Cross-module bridge edges (series 4) — amber #BD8233, dashed to signal inter-pathway crosstalk
bridge_edge_points = []
for src, tgt in bridge_edges:
    x1, y1 = pos[src]
    x2, y2 = pos[tgt]
    bridge_edge_points.append((x1, y1))
    bridge_edge_points.append((x2, y2))
    bridge_edge_points.append(None)

chart.add(
    "Cross-module Bridges",
    bridge_edge_points,
    stroke=True,
    show_dots=False,
    fill=False,
    stroke_style={"width": 2.5, "dasharray": "8 5", "linecap": "round"},
)

# Save outputs (theme-aware filenames)
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
