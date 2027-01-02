""" anyplot.ai
network-force-directed: Force-Directed Graph
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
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

# Imprint palette — one position per group, in order of size
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LAYOUT_SEED = 31  # the force layout's own random start, so any edge list lays out the same way every run
MIDLINE_PULL = 0.2  # strength of the weak pull towards the horizontal midline
FRAME_W, FRAME_H = 3100, 1450  # inner plot frame in screen pixels; the layout is scaled to it with one factor
LABEL_PT = 22  # station-name size in points
LABEL_GAP = 16  # free space kept between any two names, in pixels

# Columns: set these to your table's column names
SOURCE = "Station A"  # role: source
TARGET = "Station B"  # role: target
SOURCE_GROUP = "Group of A"  # role: source_group
TARGET_GROUP = "Group of B"  # role: target_group

# Data: the rail network of an invented coastal town, 45 stations on five lines, one row per track section;
# a station several lines share is an interchange and forms a group of its own. Replace this block with
# your own edge list, for example df = pd.read_csv("links.csv")
lines = {
    "Coast Line": [
        "Ashby", "Brinmoor", "Caldwick", "Central", "Dunmere", "Elmsea", "Market", "Fenwick", "Gullcove", "Hale",
        "Ingleby", "Jetty",
    ],
    "Harbour Line": [
        "Kelpin", "Lowmere", "Central", "Marram", "Nessby", "Tidegate", "Oysterly", "Crossway", "Pebble", "Quillon",
        "Rushby",
    ],
    "Marsh Line": ["Saltney", "Tidegate", "Tern", "Ullsea", "Market", "Vellan", "Eastgate", "Wrack", "Yarrow", "Zennor"],
    "Ridge Line": ["Abbey", "Market", "Bramley", "Crossway", "Corran", "Dovecote", "Westgate", "Egret", "Foreland", "Gannet"],
    "Cliff Line": ["Heron", "Isley", "Eastgate", "Kestrel", "Crossway", "Limpet", "Westgate", "Mussel", "Norby", "Osprey"],
}  # fmt: skip
stops = [stop for route in lines.values() for stop in route]
interchanges = {stop for stop in stops if stops.count(stop) > 1}
INTERCHANGE = "Interchange"
df = pd.DataFrame(
    [
        {
            SOURCE: a,
            TARGET: b,
            SOURCE_GROUP: INTERCHANGE if a in interchanges else line,
            TARGET_GROUP: INTERCHANGE if b in interchanges else line,
        }
        for line, route in lines.items()
        for a, b in zip(route[:-1], route[1:], strict=True)
    ]
)

# Plot: reads only df and the constants above
# Nodes: the distinct endpoints in order of appearance, each with the group its rows give it
node_ids = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))
node_group = dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)) | dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True))
# Groups by size, largest first, so the smallest group (the interchanges) takes the last colour
group_sizes = pd.Series(node_group).value_counts(sort=False)
groups = sorted(group_sizes.index, key=lambda g: -group_sizes[g])
index_of = {node: i for i, node in enumerate(node_ids)}
edge_src = np.array([index_of[s] for s in df[SOURCE]], dtype=int)
edge_tgt = np.array([index_of[t] for t in df[TARGET]], dtype=int)

# Force-directed layout (Fruchterman-Reingold), vectorised over all node pairs and edges; a weak pull
# towards the horizontal midline lets a long network string out along one direction
n = len(node_ids)
positions = np.random.default_rng(LAYOUT_SEED).random((n, 2)) * 2 - 1
k = 0.5
iterations = 400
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
    displacement[:, 1] -= MIDLINE_PULL * positions[:, 1]
    temperature = 1 - iteration / iterations
    length = np.linalg.norm(displacement, axis=1)
    moved = length > 0
    step = np.minimum(length[moved], 0.15 * temperature)
    positions[moved] += displacement[moved] / length[moved, None] * step[:, None]

# Node degrees
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)

# Node size: the number of links mapped onto a pixel range
node_size = 24 + 6.0 * degrees
node_radius = node_size / 2

# One scale for x and y: a single factor fits the layout into the frame, leaving room for the names
# (half a name's width at the left and right, a name's height above and below)
label_px = LABEL_PT * 4 / 3
half_h = label_px * 0.62
half_w = np.array([len(str(node)) * label_px * 0.6 / 2 + 6 for node in node_ids])
margin_x, margin_y = half_w.max() + 30, label_px * 1.4 + 30
span = positions.max(axis=0) - positions.min(axis=0)
scale = min((FRAME_W - 2 * margin_x) / span[0], (FRAME_H - 2 * margin_y) / span[1])
node_px = (positions - (positions.max(axis=0) + positions.min(axis=0)) / 2) * scale + [FRAME_W / 2, FRAME_H / 2]

# Names: each node's name goes right beside it, on the side and at the distance that keep it clear of
# every other node, every line and every other name (first by how few places are free)
seg_t = np.linspace(0, 1, 160)[None, :, None]
seg_pts = node_px[edge_src][:, None, :] * (1 - seg_t) + node_px[edge_tgt][:, None, :] * seg_t
seg_pts = seg_pts.reshape(-1, 2)
angles = np.arange(16) * np.pi / 8
candidates = []
for i in range(n):
    options = []
    for ring in range(6):
        for angle in angles:
            ux, uy = np.cos(angle), np.sin(angle)
            gap = 8 + ring * 10
            cx = node_px[i][0] + ux * (node_radius[i] + gap) + ux * half_w[i]
            cy = node_px[i][1] + uy * (node_radius[i] + gap) + uy * half_h
            if cx - half_w[i] < 0 or cx + half_w[i] > FRAME_W or cy - half_h < 0 or cy + half_h > FRAME_H:
                continue
            # Clearance between this name's box and every other node's circle
            dx = np.maximum(np.abs(node_px[:, 0] - cx) - half_w[i], 0)
            dy = np.maximum(np.abs(node_px[:, 1] - cy) - half_h, 0)
            node_clear = np.delete(np.hypot(dx, dy) - node_radius, i).min()
            # Distance from the box to every line, sampled along each one
            dx = np.maximum(np.abs(seg_pts[:, 0] - cx) - half_w[i], 0)
            dy = np.maximum(np.abs(seg_pts[:, 1] - cy) - half_h, 0)
            line_clear = np.hypot(dx, dy).min()
            if node_clear < 8 or line_clear < 6:
                continue
            # The name belongs to the node whose edge lies nearest its centre: it must be the own node
            centre_to_node = np.hypot(node_px[:, 0] - cx, node_px[:, 1] - cy) - node_radius
            owned = np.delete(centre_to_node, i).min() > centre_to_node[i]
            options.append((ring * 30 + (0 if owned else 100) + abs(np.sin(angle)) * 6, cx, cy))
    candidates.append(sorted(options))
name_boxes = {}
for i in sorted(range(n), key=lambda i: (len(candidates[i]), -degrees[i])):
    for _, cx, cy in candidates[i]:
        if all(
            max(abs(bx - cx) - half_w[j] - half_w[i], abs(by - cy) - half_h - half_h) >= LABEL_GAP
            for j, (bx, by) in name_boxes.items()
        ):
            name_boxes[i] = (cx, cy)
            break
    else:
        # No free place is left: keep the nearest one and leave the rest to a reader
        name_boxes[i] = (
            candidates[i][0][1:] if candidates[i] else (node_px[i][0], node_px[i][1] + node_radius[i] + half_h + 8)
        )

# Figure — canonical 3200×1800 landscape, toolbar disabled for correct PNG dimensions
p = figure(
    width=3200,
    height=1800,
    title="network-force-directed · python · bokeh · anyplot.ai",
    x_range=(0, FRAME_W),
    y_range=(0, FRAME_H),
    match_aspect=True,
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

# Caption — names the encodings
p.add_layout(
    Title(
        text="Link = track between two neighboring stations · node size = number of links",
        text_font_size="30pt",
        text_font_style="normal",
        text_color=INK_SOFT,
        align="center",
    ),
    "above",
)

# Links — solid, below the nodes
p.segment(
    x0=node_px[edge_src, 0],
    y0=node_px[edge_src, 1],
    x1=node_px[edge_tgt, 0],
    y1=node_px[edge_tgt, 1],
    line_color=INK_SOFT,
    line_alpha=0.75,
    line_width=4,
)

# Nodes — one renderer per group for legend and hover
node_renderers = []
for group_idx, name in enumerate(groups):
    color = IMPRINT_PALETTE[group_idx % len(IMPRINT_PALETTE)]
    members = [i for i, node in enumerate(node_ids) if node_group[node] == name]
    source = ColumnDataSource(
        data={
            "x": node_px[members, 0],
            "y": node_px[members, 1],
            "size": node_size[members],
            "degree": degrees[members],
            "station": [str(node_ids[i]) for i in members],
            "group": [str(name)] * len(members),
        }
    )
    renderer = p.scatter(
        x="x",
        y="y",
        size="size",
        source=source,
        fill_color=color,
        fill_alpha=1.0,
        line_color=PAGE_BG,
        line_width=3,
        legend_label=str(name),
    )
    node_renderers.append(renderer)

# Hover tool scoped to node renderers
p.add_tools(
    HoverTool(renderers=node_renderers, tooltips=[("Station", "@station"), ("Group", "@group"), ("Links", "@degree")])
)

# Names — every station, in a box whose centre sits at the chosen spot; offsets are screen pixels
# from the node, and bokeh's y offsets grow downwards
name_source = ColumnDataSource(
    data={
        "x": node_px[:, 0],
        "y": node_px[:, 1],
        "dx": [name_boxes[i][0] - node_px[i][0] for i in range(n)],
        "dy": [node_px[i][1] - name_boxes[i][1] for i in range(n)],
        "text": [str(node) for node in node_ids],
    }
)
p.text(
    x="x",
    y="y",
    x_offset="dx",
    y_offset="dy",
    text="text",
    source=name_source,
    text_font_size=f"{LABEL_PT}pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    text_color=INK,
)

# Frame anchors — invisible points at the frame corners, so matching the aspect keeps the whole frame
p.scatter(x=[0, FRAME_W], y=[0, FRAME_H], size=1, alpha=0)

# Legend — one row below the network
legend = p.legend[0]
p.add_layout(legend, "below")
legend.orientation = "horizontal"
legend.location = "center"
legend.label_text_font_size = "30pt"
legend.label_text_color = INK_SOFT
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.95
legend.border_line_color = INK_SOFT
legend.border_line_alpha = 0.4
legend.spacing = 40
legend.padding = 18
legend.margin = 10
legend.glyph_height = 70
legend.glyph_width = 70
legend.label_standoff = 12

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
