"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-01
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
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one position per team in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # cross-team bridges and the top-hub ring

# Constants
LAYOUT_SEED = 42  # fixed seed so the force layout is reproducible
ITERATIONS = 200  # enough cooling steps for the layout to settle
HUB_QUANTILE = 0.9  # nodes at or above this degree quantile are labelled as hubs

# Columns: set these to your edge list's column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
rng = np.random.default_rng(42)
team_names = ["Engineering", "Marketing", "Sales"]
team_sizes = [18, 17, 15]
team_of = np.repeat(np.arange(3), team_sizes)
pairs = []
for lo, hi in zip([0, 18, 35], [18, 35, 50], strict=True):
    for i in range(lo, hi):
        for j in range(i + 1, hi):
            if rng.random() < 0.3:
                pairs.append((i, j))
pairs += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
df = pd.DataFrame(
    {
        SOURCE: [f"P{i:02d}" for i, _ in pairs],
        TARGET: [f"P{j:02d}" for _, j in pairs],
        SOURCE_GROUP: [team_names[team_of[i]] for i, _ in pairs],
        TARGET_GROUP: [team_names[team_of[j]] for _, j in pairs],
    }
)

# Plot
# Nodes: the distinct values of source and target, each with its group
nodes = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["node", "team"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["node", "team"], axis=1),
    ]
).drop_duplicates("node", ignore_index=True)
index_of = {name: i for i, name in enumerate(nodes["node"])}
src = df[SOURCE].map(index_of).to_numpy()
tgt = df[TARGET].map(index_of).to_numpy()
n = len(nodes)
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)
teams = list(pd.unique(nodes["team"]))
is_bridge = (df[SOURCE_GROUP] != df[TARGET_GROUP]).to_numpy()

# Force-directed layout (Fruchterman-Reingold): all nodes repel, edges attract
k = 0.5
layout_rng = np.random.default_rng(LAYOUT_SEED)
positions = layout_rng.uniform(-1, 1, (n, 2))
for iteration in range(ITERATIONS):
    delta = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
    displacement = ((k * k / dist**2)[:, :, None] * delta).sum(axis=1)
    edge_delta = positions[src] - positions[tgt]
    edge_dist = np.maximum(np.linalg.norm(edge_delta, axis=1), 0.01)
    pull = (edge_dist / k)[:, None] * edge_delta
    np.add.at(displacement, src, -pull)
    np.add.at(displacement, tgt, pull)
    step = np.linalg.norm(displacement, axis=1)
    temperature = 1 - iteration / ITERATIONS
    positions += displacement / np.maximum(step, 1e-12)[:, None] * np.minimum(step, 0.15 * temperature)[:, None]

# Normalise into the left part of the frame; the right part holds the legend
X_RANGE, Y_RANGE = (-0.05, 1.5), (-0.05, 1.05)
spans = positions.max(axis=0) - positions.min(axis=0)
positions = (positions - positions.min(axis=0)) / spans
positions = positions * [1.0, 0.9] + [0.03, 0.05]
nodes["x"], nodes["y"] = positions[:, 0], positions[:, 1]
nodes["degree"] = degree
nodes["size"] = 16 + 2 * degree
top_hub = int(degree.argmax())

# Figure — canonical 3200×1800 landscape, toolbar disabled for correct PNG dimensions
MARGINS = {"left": 50, "right": 50, "top": 110, "bottom": 50}
p = figure(
    width=3200,
    height=1800,
    title="network-force-directed · python · bokeh · anyplot.ai",
    x_range=X_RANGE,
    y_range=Y_RANGE,
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_bottom=MARGINS["bottom"],
    min_border_left=MARGINS["left"],
    min_border_top=MARGINS["top"],
    min_border_right=MARGINS["right"],
)
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

# Intra-team edges — subtle, thin
inside, bridge = ~is_bridge, is_bridge
p.segment(
    x0=positions[src[inside], 0],
    y0=positions[src[inside], 1],
    x1=positions[tgt[inside], 0],
    y1=positions[tgt[inside], 1],
    line_color=INK_SOFT,
    line_alpha=0.22,
    line_width=1.5,
)

# Cross-team bridges — amber and dashed
p.segment(
    x0=positions[src[bridge], 0],
    y0=positions[src[bridge], 1],
    x1=positions[tgt[bridge], 0],
    y1=positions[tgt[bridge], 1],
    line_color=ANYPLOT_AMBER,
    line_alpha=0.75,
    line_width=3.0,
    line_dash="dashed",
)

# Nodes — one renderer per team, colour by team, size by degree
node_renderers = []
for color, team in zip(IMPRINT_PALETTE, teams, strict=False):
    source = ColumnDataSource(nodes[nodes["team"] == team])
    node_renderers.append(
        p.scatter(
            x="x", y="y", size="size", source=source, fill_color=color, fill_alpha=0.9, line_color=PAGE_BG, line_width=2
        )
    )
p.add_tools(
    HoverTool(renderers=node_renderers, tooltips=[("Team", "@team"), ("Person", "@node"), ("Connections", "@degree")])
)

# Ring around the single best-connected node
ring_size = nodes.loc[top_hub, "size"] + 20
p.scatter(
    x=[positions[top_hub, 0]],
    y=[positions[top_hub, 1]],
    size=[ring_size],
    fill_color=None,
    line_color=ANYPLOT_AMBER,
    line_width=4,
    line_alpha=0.85,
)

# Hub labels — placed beside their own hub, clear of every node and of each other
LABEL_PT = 32
font_px = LABEL_PT * 4 / 3
frame_w = 3200 - MARGINS["left"] - MARGINS["right"]
frame_h = 1800 - MARGINS["top"] - MARGINS["bottom"]
px = np.column_stack(
    [
        (positions[:, 0] - X_RANGE[0]) * frame_w / (X_RANGE[1] - X_RANGE[0]),
        (positions[:, 1] - Y_RANGE[0]) * frame_h / (Y_RANGE[1] - Y_RANGE[0]),
    ]
)
radius = nodes["size"].to_numpy() / 2 + 3
radius[top_hub] = ring_size / 2 + 4
hubs = np.flatnonzero(degree >= np.quantile(degree, HUB_QUANTILE))
directions = [(0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1), (1, -1), (-1, -1)]
placed, label_x, label_y, label_text = [], [], [], []
for hub in hubs[np.argsort(-degree[hubs])]:
    text = "Top Hub" if hub == top_hub else "Hub"
    half_w, half_h = len(text) * font_px * 0.34, font_px * 0.62
    spot = None
    for gap in (10, 24, 44, 70):
        for dx, dy in directions:
            cx = px[hub, 0] + dx * (radius[hub] + gap + half_w)
            cy = px[hub, 1] + dy * (radius[hub] + gap + half_h)
            nearest = np.maximum(np.abs(px - [cx, cy]) - [half_w, half_h], 0)
            clear = (np.linalg.norm(nearest, axis=1) > radius + 6).all()
            clear &= all(abs(cx - ox) > half_w + ow or abs(cy - oy) > half_h + oh for ox, oy, ow, oh in placed)
            clear &= half_w < cx < frame_w - half_w and half_h < cy < frame_h - half_h
            if clear:
                spot = (cx, cy)
                break
        if spot:
            break
    if spot:
        placed.append((*spot, half_w, half_h))
        label_x.append(spot[0] * (X_RANGE[1] - X_RANGE[0]) / frame_w + X_RANGE[0])
        label_y.append(spot[1] * (Y_RANGE[1] - Y_RANGE[0]) / frame_h + Y_RANGE[0])
        label_text.append(text)
p.text(
    x=label_x,
    y=label_y,
    text=label_text,
    text_font_size=f"{LABEL_PT}pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    text_color=INK,
)

# Legend keys — one glyph parked outside the visible range, at fixed sizes, so every key is as large as a node
OFF = -10
for color, team in zip(IMPRINT_PALETTE, teams, strict=False):
    p.scatter(x=[OFF], y=[OFF], size=34, fill_color=color, fill_alpha=0.9, line_color=PAGE_BG, legend_label=team)
p.line(
    x=[OFF, OFF],
    y=[OFF, OFF],
    line_color=ANYPLOT_AMBER,
    line_width=5,
    line_dash="dashed",
    legend_label="Cross-team link",
)
p.scatter(x=[OFF], y=[OFF], size=44, fill_color=None, line_color=ANYPLOT_AMBER, line_width=4, legend_label="Top hub")

p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 28
p.legend.glyph_height = 80
p.legend.glyph_width = 80
p.legend.label_standoff = 16

# Size key — legend keys are scaled to one box, so node size gets a caption
p.add_layout(
    Label(
        x=3200 - MARGINS["right"] - 780,
        y=MARGINS["bottom"] + 30,
        x_units="screen",
        y_units="screen",
        text="Node size = number of connections",
        text_font_size="34pt",
        text_color=INK_SOFT,
    )
)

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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
