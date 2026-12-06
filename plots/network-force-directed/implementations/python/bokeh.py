""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-06
"""

# Remove the script's own directory from sys.path so 'bokeh.py' doesn't shadow
# the installed bokeh package (this file is named bokeh.py).
import os as _os
import sys as _sys


_script_dir = _os.path.dirname(_os.path.abspath(__file__))
_sys.path = [p for p in _sys.path if _os.path.abspath(p or ".") != _script_dir]
del _sys, _os

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one position per community, in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 72  # the force layout's own random start, so any edge list lays out the same way every run

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source team"  # role: source_group
TARGET_GROUP = "Target team"  # role: target_group

# Data: 50-node company social network with 3 communities, one row per edge; replace this block with
# your own edge list, for example df = pd.read_csv("friendships.csv")
np.random.seed(42)

people = [
    "Ava", "Ben", "Chloe", "Daniel", "Elena", "Felix", "Grace", "Hugo", "Iris", "Jonas",
    "Kira", "Leo", "Maya", "Nils", "Olivia", "Paul", "Quinn", "Rosa", "Sam", "Tara",
    "Umar", "Vera", "Will", "Xenia", "Yusuf", "Zoe", "Aaron", "Bianca", "Carlos", "Dana",
    "Emil", "Fiona", "Gabe", "Hana", "Ivan", "Julia", "Karl", "Lena", "Marco", "Nora",
    "Oscar", "Priya", "Rafael", "Sofia", "Theo", "Uma", "Victor", "Wendy", "Yara", "Zack",
]  # fmt: skip
community_sizes = [18, 17, 15]
community_names = ["Engineering", "Marketing", "Sales"]
node_team = [name for name, size in zip(community_names, community_sizes, strict=True) for _ in range(size)]

# Intra-community edges (dense within each team)
boundaries = [0, 18, 35, 50]
intra_edges = []
for c in range(3):
    start, end = boundaries[c], boundaries[c + 1]
    for i in range(start, end):
        for j in range(i + 1, end):
            if np.random.random() < 0.3:
                intra_edges.append((i, j))

# Inter-community bridge edges (sparse — highlight cross-team links)
bridge_edges = [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
df = pd.DataFrame(
    [
        {SOURCE: people[src], TARGET: people[tgt], SOURCE_GROUP: node_team[src], TARGET_GROUP: node_team[tgt]}
        for src, tgt in intra_edges + bridge_edges
    ]
)

# Plot: reads only df and the constants above
# Nodes: the distinct endpoints in order of appearance, each with the team its edges give it
node_ids = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))
node_group = dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)) | dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True))
groups = list(pd.unique(pd.concat([df[SOURCE_GROUP], df[TARGET_GROUP]])))
index_of = {node: i for i, node in enumerate(node_ids)}
all_edges = [(index_of[src], index_of[tgt]) for src, tgt in zip(df[SOURCE], df[TARGET], strict=True)]
# Bridge edges join two different teams
is_bridge = (df[SOURCE_GROUP] != df[TARGET_GROUP]).to_numpy()
intra_pairs = [edge for edge, bridge in zip(all_edges, is_bridge, strict=True) if not bridge]
bridge_pairs = [edge for edge, bridge in zip(all_edges, is_bridge, strict=True) if bridge]

# Force-directed layout (Fruchterman-Reingold), vectorised over all node pairs and edges
n = len(node_ids)
positions = np.random.default_rng(LAYOUT_SEED).random((n, 2)) * 2 - 1
k = 0.5
iterations = 200
edge_src = np.array([src for src, _ in all_edges], dtype=int)
edge_tgt = np.array([tgt for _, tgt in all_edges], dtype=int)

for iteration in range(iterations):
    # Every pair repels; a node's distance to itself is clamped but its difference is zero, so it adds nothing
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = ((k * k / dist)[:, :, None] * (diff / dist[:, :, None])).sum(axis=1)
    # Every edge attracts its two ends; add.at sums the pulls on a node that several edges share
    diff = positions[edge_src] - positions[edge_tgt]
    dist = np.maximum(np.linalg.norm(diff, axis=1), 0.01)
    attractive = (dist * dist / k)[:, None] * (diff / dist[:, None])
    np.add.at(displacement, edge_src, -attractive)
    np.add.at(displacement, edge_tgt, attractive)
    temperature = 1 - iteration / iterations
    length = np.linalg.norm(displacement, axis=1)
    moved = length > 0
    step = np.minimum(length[moved], 0.15 * temperature)
    positions[moved] += displacement[moved] / length[moved, None] * step[:, None]

# Normalize positions to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Node degrees
degrees = np.zeros(n, dtype=int)
for src, tgt in all_edges:
    degrees[src] += 1
    degrees[tgt] += 1

# Node size: degree mapped onto a pixel range whose top follows the layout's typical nearest-neighbour
# distance, so the nodes read well on the canvas and stay apart however many there are
node_px = positions * [3100 / 1.1, 1600 / 1.1]  # approximate screen pixels of the plot frame
node_gaps = np.hypot(*(node_px[:, None, :] - node_px[None, :, :]).transpose(2, 0, 1))
np.fill_diagonal(node_gaps, np.inf)
size_max = float(np.clip(0.6 * np.median(node_gaps.min(axis=1)), 12, 60))
node_size = size_max * (0.45 + 0.55 * degrees / max(degrees.max(), 1))

# Figure — canonical 3200×1800 landscape, toolbar disabled for correct PNG dimensions
p = figure(
    width=3200,
    height=1800,
    title="network-force-directed · python · bokeh · anyplot.ai",
    x_range=(-0.05, 1.05),
    y_range=(-0.05, 1.05),
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_bottom=50,
    min_border_left=50,
    min_border_top=110,
    min_border_right=50,
)

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

# Intra-community edges — subtle, thin
p.segment(
    x0=[positions[src][0] for src, _ in intra_pairs],
    y0=[positions[src][1] for src, _ in intra_pairs],
    x1=[positions[tgt][0] for _, tgt in intra_pairs],
    y1=[positions[tgt][1] for _, tgt in intra_pairs],
    line_color=INK_SOFT,
    line_alpha=0.22,
    line_width=1.5,
)

# Caption — names the size encoding
p.add_layout(
    Title(
        text="Node size = number of connections · dashed lines link people across teams",
        text_font_size="30pt",
        text_font_style="normal",
        text_color=INK_SOFT,
        align="center",
    ),
    "above",
)

# Bridge edges — the intra-team edges' width (width would encode weight), set apart by dash and darker ink
bridge_renderer = p.segment(
    x0=[positions[src][0] for src, _ in bridge_pairs],
    y0=[positions[src][1] for src, _ in bridge_pairs],
    x1=[positions[tgt][0] for _, tgt in bridge_pairs],
    y1=[positions[tgt][1] for _, tgt in bridge_pairs],
    line_color=INK,
    line_alpha=0.85,
    line_width=1.5,
    line_dash=[14, 8],
    legend_label="Cross-team link",
)

# Nodes — one renderer per community for legend and hover
node_renderers = []
for comm_idx, name in enumerate(groups):
    color = IMPRINT_PALETTE[comm_idx % len(IMPRINT_PALETTE)]
    members = [i for i, node in enumerate(node_ids) if node_group[node] == name]
    x_vals = [positions[i][0] for i in members]
    y_vals = [positions[i][1] for i in members]
    size_vals = [float(node_size[i]) for i in members]
    degree_vals = [int(degrees[i]) for i in members]

    source = ColumnDataSource(
        data={
            "x": x_vals,
            "y": y_vals,
            "size": size_vals,
            "degree": degree_vals,
            "person": [str(node_ids[i]) for i in members],
            "team": [str(name)] * len(members),
        }
    )

    renderer = p.scatter(
        x="x",
        y="y",
        size="size",
        source=source,
        fill_color=color,
        fill_alpha=0.9,
        line_color=PAGE_BG,
        line_width=2,
        legend_label=str(name),
    )
    node_renderers.append(renderer)

# Hover tool scoped to node renderers
p.add_tools(
    HoverTool(renderers=node_renderers, tooltips=[("Name", "@person"), ("Team", "@team"), ("Connections", "@degree")])
)

# Spotlight — a ring around the highest-degree node, keyed in the legend
top_hub_id = int(np.argmax(degrees))
p.scatter(
    x=[positions[top_hub_id][0]],
    y=[positions[top_hub_id][1]],
    size=[float(node_size[top_hub_id]) + 20],
    fill_color=None,
    line_color=INK,
    line_width=4,
    line_alpha=0.85,
    legend_label="Most connections",
)

# Hub labels — names of the best-connected people (about one in ten), each placed on the side of
# its node that covers no other node and sits nearest the node it names, so each name is unambiguous
node_radius = node_size / 2
hub_ids = list(np.argsort(-degrees, kind="stable")[: max(1, n // 10)])
hub_x, hub_y, hub_dx, hub_dy, hub_labels = [], [], [], [], []
placed_boxes = []
for i in hub_ids:
    label = str(node_ids[i])
    half_w, half_h = len(label) * 10 + 6, 20
    gap = node_radius[i] + (24 if i == top_hub_id else 10)  # the top hub's ring is 10 px wider
    best = None
    for ux, uy in [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]:
        cx = node_px[i][0] + ux * (gap + half_w)
        cy = node_px[i][1] + uy * (gap + half_h)
        # Clearance between this label box and every other node circle and placed label
        dx = np.maximum(np.abs(node_px[:, 0] - cx) - half_w, 0)
        dy = np.maximum(np.abs(node_px[:, 1] - cy) - half_h, 0)
        clearance = np.delete(np.hypot(dx, dy) - node_radius, i).min()
        for bx, by, bw, bh in placed_boxes:
            box_gap = max(abs(bx - cx) - bw - half_w, abs(by - cy) - bh - half_h)
            clearance = min(clearance, box_gap)
        # The eye pairs a label with the node whose edge is nearest the label's centre: rank the
        # sides that cover nothing by how much farther the nearest other node is than the own one
        centre_to_node = np.hypot(node_px[:, 0] - cx, node_px[:, 1] - cy) - node_radius
        margin = np.delete(centre_to_node, i).min() - centre_to_node[i]
        score = (clearance > 4, margin)
        if best is None or score > best[0]:
            # bokeh's screen offsets grow downwards, so the y offset flips sign
            best = (score, cx, cy, ux * (gap + half_w), -uy * (gap + half_h))
    placed_boxes.append((best[1], best[2], half_w, half_h))
    hub_x.append(positions[i][0])
    hub_y.append(positions[i][1])
    hub_dx.append(best[3])
    hub_dy.append(best[4])
    hub_labels.append(label)

hub_source = ColumnDataSource(data={"x": hub_x, "y": hub_y, "dx": hub_dx, "dy": hub_dy, "text": hub_labels})
p.text(
    x="x",
    y="y",
    x_offset="dx",
    y_offset="dy",
    text="text",
    source=hub_source,
    text_font_size="24pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    text_color=INK,
)

# Legend — inside plot frame, top-left; the teams first, then the cross-team link and the ring
p.legend.items = p.legend.items[1:-1] + [p.legend.items[0], p.legend.items[-1]]
p.legend.title = "Teams"
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 28
# bokeh draws a legend marker at 0.4 × the glyph box, so a 90 px box gives a 36 px key
p.legend.glyph_height = 90
p.legend.glyph_width = 90
p.legend.label_standoff = 16

# Save HTML (interactive artifact)
output_file(f"plot-{THEME}.html", title="network-force-directed · python · bokeh · anyplot.ai")
save(p)

# Screenshot via headless Chrome — CDP sets exact viewport (set_window_size alone is insufficient)
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so no default-white edge shows through the canvas border
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
