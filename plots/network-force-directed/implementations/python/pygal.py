""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Created: 2026-12-05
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

# Constants
HUB_SHARE = 0.15  # the best-connected share of nodes counts as hubs and gets a printed name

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
proteins = {
    "Metabolism": [
        "HK1", "HK2", "GPI", "PFKM", "ALDOA", "TPI1", "GAPDH", "PGK1",
        "PGAM1", "ENO1", "PKM", "LDHA", "G6PD", "PGD", "TKT",
    ],
    "Signaling": [
        "EGFR", "GRB2", "SOS1", "HRAS", "RAF1", "MAP2K1", "MAPK1",
        "MAPK3", "PIK3CA", "AKT1", "PTEN", "MTOR", "SHC1",
    ],
    "Gene Regulation": ["TP53", "MYC", "MAX", "SP1", "JUN", "FOS", "CREB1", "EP300", "CTNNB1", "STAT3"],
}  # fmt: skip
names = [p for group in proteins.values() for p in group]
module_of = [module for module, group in proteins.items() for _ in group]
bounds = np.cumsum([0, *(len(group) for group in proteins.values())])
pairs = []
for lo, hi in zip(bounds[:-1], bounds[1:], strict=True):  # dense within functional groups
    for i in range(lo, hi):
        for j in range(i + 1, hi):
            if np.random.random() < 0.25:
                pairs.append((i, j, False))
# Sparse bridges: crosstalk between pathways
pairs += [(i, j, True) for i, j in [(0, 15), (5, 18), (10, 22), (15, 28), (20, 32), (25, 35), (3, 30)]]
linked = {p for pair in pairs for p in pair[:2]}
rows = [(names[i], names[j], module_of[i], module_of[j], flag) for i, j, flag in pairs]
rows += [(names[i], None, module_of[i], None, False) for i in range(len(names)) if i not in linked]
df = pd.DataFrame(rows, columns=[SOURCE, TARGET, MODULE, TARGET_MODULE, BRIDGE])

# Plot: nodes, degrees and the layout are derived from df
linked_rows = df[df[TARGET].notna()]
edges = list(zip(linked_rows[SOURCE], linked_rows[TARGET], strict=True))
bridge_flags = [pd.notna(flag) and bool(flag) for flag in linked_rows[BRIDGE]]
module_by_node = dict(zip(df[SOURCE], df[MODULE], strict=True))
module_by_node.update(zip(linked_rows[TARGET], linked_rows[TARGET_MODULE], strict=True))
module_names = list(dict.fromkeys(module_by_node.values()))
n = len(module_by_node)
nodes = [{"id": p, "module": module_names.index(module)} for p, module in module_by_node.items()]
# Node ids are labels, not positions: the layout arrays are indexed by each node's place in `nodes`
index_of = {node["id"]: i for i, node in enumerate(nodes)}
edge_index = [(index_of[s], index_of[t]) for s, t in edges]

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
    for src, tgt in edge_index:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive_force = (dist * dist / k) * (diff / dist)
        displacement[src] -= attractive_force
        displacement[tgt] += attractive_force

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
module_colors = tuple(IMPRINT[i % len(IMPRINT)] for i in range(len(module_names)))
BRIDGE_COLOR = IMPRINT[3]  # #BD8233 amber — visually distinct cross-module connector
series_colors = (*module_colors, INK_MUTED, BRIDGE_COLOR)  # nodes first → Metabolism gets #009E73

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=series_colors,
    value_colors=(INK,) * len(series_colors),
    value_label_font_size=46,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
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
    x_title="Node size = number of interactions (degree)",
    print_labels=True,
    show_legend=True,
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
    margin=60,
    range=(0, span + 2 * margin),
    xrange=(0, span + 2 * margin),
)

# Node series added FIRST — Metabolism is series 0 and receives Imprint #009E73.
# Hubs (the top share of nodes by degree) carry a printed label; every node keeps its tooltip.
min_radius, max_radius = 12, 35
max_degree = max(max(degrees.values()), 1)
hub_count = max(1, round(HUB_SHARE * n))
hub_degree = sorted(degrees.values(), reverse=True)[hub_count - 1]
for mod_idx, mod_name in enumerate(module_names):
    node_points = []
    for node in (node for node in nodes if node["module"] == mod_idx):
        x, y = pos[node["id"]]
        degree = degrees[node["id"]]
        radius = min_radius + (max_radius - min_radius) * (degree / max_degree)
        point = {
            "value": (x, y),
            "formatter": lambda _, p=node["id"], d=degree: f"{p} · {d} interactions",
            "node": {"r": round(radius, 1)},
        }
        if degree >= hub_degree and degree > 0:
            point["label"] = node["id"]
        node_points.append(point)
    chart.add(mod_name, node_points, stroke=False)

# Edges as None-separated segments: intra-module in INK_MUTED, cross-module bridges in amber
intra_edge_points = []
bridge_edge_points = []
for (src, tgt), is_bridge in zip(edges, bridge_flags, strict=True):
    segment = [tuple(pos[src]), tuple(pos[tgt]), None]
    (bridge_edge_points if is_bridge else intra_edge_points).extend(segment)

chart.add("Interactions", intra_edge_points, stroke=True, show_dots=False, fill=False)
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
