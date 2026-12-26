"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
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
from bokeh.models import ColumnDataSource, HoverTool, Range1d, Title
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
LAYOUT_SEED = 25  # the force layout's own random start, so any edge list lays out the same way every run

# Columns: set these to your table's column names
SOURCE = "Station A"  # role: source
TARGET = "Station B"  # role: target
SOURCE_GROUP = "Group A"  # role: source_group
TARGET_GROUP = "Group B"  # role: target_group

# Data: invented rail network of a town strung out along a coast, 45 stations on five lines, one row per
# track section between two neighboring stations; replace this block with your own edge list, for example
# df = pd.read_csv("track_sections.csv")
INTERCHANGE = "Interchange"
lines = {
    "Harbour Line": [
        "Pier Road", "Net Loft", "Fish Market", "Gull Street", "Tide Gate", "Central", "Mill Lane",
        "Chapel Hill", "Westgate", "Rope Walk", "Cove End",
    ],
    "Coast Line": [
        "Driftwood", "Shingle Bay", "Central", "Kelp Street", "Quay Junction", "Barnacle Road",
        "Oyster Bank", "Saltpan", "Samphire", "Marram", "Spit Point",
    ],
    "Cliff Line": [
        "Gorse Top", "Westgate", "Heron Walk", "Bell Rock", "Central", "Anchor Hill", "Lighthouse",
        "Chalk Pit", "Fossil Cove", "Windmill", "Beacon Ridge",
    ],
    "Dune Line": [
        "Sandbar", "Fish Market", "Lobster Row", "Quay Junction", "Ferry Steps", "Pilot House", "Lighthouse",
        "Starfish Way", "Reedmace", "Estuary Farm",
    ],
    "Marsh Line": [
        "Quay Junction", "Boatyard", "Wherry Dock", "Saltpan", "Peat Cut", "Heath Gate", "Curlew Hide",
        "Sluice", "Eel Fen", "Mudflat Halt",
    ],
}  # fmt: skip
sections = [(name, a, b) for name, stops in lines.items() for a, b in zip(stops[:-1], stops[1:], strict=True)]
served = pd.Series(
    [name for name, stops in lines.items() for _ in stops], index=[s for stops in lines.values() for s in stops]
)
# A station served by two or more lines is an interchange and forms a group of its own
station_group = {
    station: (INTERCHANGE if (served.index == station).sum() > 1 else served[station])
    for station in served.index.unique()
}
df = pd.DataFrame(
    [{SOURCE: a, TARGET: b, SOURCE_GROUP: station_group[a], TARGET_GROUP: station_group[b]} for _, a, b in sections]
)

# Plot: reads only df and the constants above
# Nodes: the distinct endpoints in order of appearance, each with the group its rows give it
node_ids = list(pd.unique(pd.concat([df[SOURCE], df[TARGET]])))
node_group = dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)) | dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True))
index_of = {node: i for i, node in enumerate(node_ids)}
edge_src = np.array([index_of[s] for s in df[SOURCE]], dtype=int)
edge_tgt = np.array([index_of[t] for t in df[TARGET]], dtype=int)
n = len(node_ids)

# Groups, largest first, so the smaller interchange group takes the last color
group_size = pd.Series(node_group).value_counts()
groups = sorted(group_size.index, key=lambda g: (-group_size[g], list(node_group.values()).index(g)))

# Force-directed layout (Fruchterman-Reingold), vectorised over all node pairs and edges
positions = np.random.default_rng(LAYOUT_SEED).random((n, 2)) * 2 - 1
k = 0.5
iterations = 300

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

# One scale for x and y: the layout keeps its shape and is centred in the frame
FRAME_W, FRAME_H = 3100, 1500  # approximate pixel size of the plot frame
span = positions.max(axis=0) - positions.min(axis=0)
pixels_per_unit = 0.84 * min(FRAME_W / span[0], FRAME_H / span[1])
centre = (positions.max(axis=0) + positions.min(axis=0)) / 2
node_px = (positions - centre) * pixels_per_unit
positions = node_px / pixels_per_unit

# Node degrees: the number of links of each station
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)

# Node size: degree mapped onto a pixel range whose top follows the layout's typical nearest-neighbour
# distance, so the nodes read well on the canvas and stay apart however many there are
node_gaps = np.hypot(*(node_px[:, None, :] - node_px[None, :, :]).transpose(2, 0, 1))
np.fill_diagonal(node_gaps, np.inf)
size_max = float(np.clip(0.7 * np.median(node_gaps.min(axis=1)), 14, 60))
node_size = size_max * (0.5 + 0.5 * degrees / max(degrees.max(), 1))
node_radius = node_size / 2

# Figure — canonical 3200×1800 landscape, toolbar disabled for correct PNG dimensions
p = figure(
    width=3200,
    height=1800,
    title="network-force-directed · python · bokeh · anyplot.ai",
    x_range=Range1d(-FRAME_W / 2 / pixels_per_unit, FRAME_W / 2 / pixels_per_unit),
    y_range=Range1d(-FRAME_H / 2 / pixels_per_unit, FRAME_H / 2 / pixels_per_unit),
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_bottom=40,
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

# Caption — names what a link and the node size stand for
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

# Links — solid, one line per track section, drawn under the nodes
p.segment(
    x0=positions[edge_src, 0],
    y0=positions[edge_src, 1],
    x1=positions[edge_tgt, 0],
    y1=positions[edge_tgt, 1],
    line_color=INK_SOFT,
    line_alpha=0.8,
    line_width=3.5,
)

# Nodes — one renderer per group for legend and hover
node_renderers = []
for group_idx, name in enumerate(groups):
    members = [i for i, node in enumerate(node_ids) if node_group[node] == name]
    source = ColumnDataSource(
        data={
            "x": positions[members, 0],
            "y": positions[members, 1],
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
        fill_color=IMPRINT_PALETTE[group_idx % len(IMPRINT_PALETTE)],
        fill_alpha=0.95,
        line_color=PAGE_BG,
        line_width=2.5,
        legend_label=str(name),
    )
    node_renderers.append(renderer)

# Hover tool scoped to node renderers
p.add_tools(
    HoverTool(renderers=node_renderers, tooltips=[("Station", "@station"), ("Group", "@group"), ("Links", "@degree")])
)

# Names — every station up to 60 nodes, only the best-connected tenth above that. Each name sits on the side
# of its node that covers no other node or name, crosses the fewest links and is nearest the node it names
LABEL_PT = 26
CHAR_W = LABEL_PT * 0.74 * 0.7  # approximate pixel width of a character
label_ids = np.argsort(-degrees, kind="stable")
if n > 60:
    label_ids = label_ids[: max(1, n // 10)]
# Sample points along every link, to count how many a name would sit on
t_along = np.linspace(0, 1, 60)[None, :, None]
link_pts = (node_px[edge_src][:, None, :] * (1 - t_along) + node_px[edge_tgt][:, None, :] * t_along).reshape(-1, 2)
link_owner = np.repeat(np.arange(len(edge_src)), 60)
label_x, label_y, label_dx, label_dy, label_text = [], [], [], [], []
placed_boxes = []
for i in label_ids:
    label = str(node_ids[i])
    half_w, half_h = len(label) * CHAR_W / 2 + 6, LABEL_PT * 0.74 * 0.65
    best = None
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]
    directions += [(sx * 1.0, sy * 0.5) for sx in (-1, 1) for sy in (-1, 1)]
    directions += [(sx * 0.5, sy * 1.0) for sx in (-1, 1) for sy in (-1, 1)]
    # Nearest first: a farther ring of candidates only wins when the nearer ones collide
    for reach, (ux, uy) in [(r, d) for r in (8, 22) for d in directions]:
        gap = node_radius[i] + reach
        cx = node_px[i][0] + ux * (gap + half_w)
        cy = node_px[i][1] + uy * (gap + half_h)
        # Clearance between this name's box and every other node circle and placed name
        dx = np.maximum(np.abs(node_px[:, 0] - cx) - half_w, 0)
        dy = np.maximum(np.abs(node_px[:, 1] - cy) - half_h, 0)
        clearance = np.delete(np.hypot(dx, dy) - node_radius, i).min()
        for bx, by, bw, bh in placed_boxes:
            clearance = min(clearance, max(abs(bx - cx) - bw - half_w, abs(by - cy) - bh - half_h))
        # Links under the name, not counting the points inside the node it names
        inside = (np.abs(link_pts[:, 0] - cx) < half_w + 3) & (np.abs(link_pts[:, 1] - cy) < half_h + 3)
        covered = int(inside.sum())
        # The eye pairs a name with the node whose edge is nearest the name's centre
        centre_to_node = np.hypot(node_px[:, 0] - cx, node_px[:, 1] - cy) - node_radius
        margin = np.delete(centre_to_node, i).min() - centre_to_node[i]
        # A name must also lie wholly inside the plot frame, or the frame clips it
        in_frame = abs(cx) + half_w < FRAME_W / 2 and abs(cy) + half_h < FRAME_H / 2
        score = (in_frame, clearance > 10, margin > 4, -covered, margin)
        if best is None or score > best[0]:
            # bokeh's screen offsets grow downwards, so the y offset flips sign
            best = (score, cx, cy, ux * (gap + half_w), -uy * (gap + half_h))
    placed_boxes.append((best[1], best[2], half_w, half_h))
    label_x.append(positions[i][0])
    label_y.append(positions[i][1])
    label_dx.append(best[3])
    label_dy.append(best[4])
    label_text.append(label)

label_source = ColumnDataSource(data={"x": label_x, "y": label_y, "dx": label_dx, "dy": label_dy, "text": label_text})
p.text(
    x="x",
    y="y",
    x_offset="dx",
    y_offset="dy",
    text="text",
    source=label_source,
    text_font_size=f"{LABEL_PT}pt",
    text_font_style="normal",
    text_align="center",
    text_baseline="middle",
    text_color=INK,
)

# Legend — one row below the network
p.legend.orientation = "horizontal"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.spacing = 36
p.legend.padding = 18
p.legend.margin = 14
p.legend.glyph_height = 60
p.legend.glyph_width = 60
p.legend.label_standoff = 14
p.legend.location = "center"
p.add_layout(p.legend[0], "below")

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
