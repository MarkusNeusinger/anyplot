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
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one position per team, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # bridge edges — cross-community connections

# Constants
WITHIN = "Within team"  # edge type inside one team
BRIDGE = "Cross-team"  # edge type between teams

# Columns: set these to your table's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
LINK = "Link type"  # role: extra
NODE = "Person"  # role: nodes
TEAM = "Team"  # role: extra

# Data: replace this block with your own edge list and node table, for example df = pd.read_csv("edges.csv")
np.random.seed(42)

team_sizes = {"Engineering": 18, "Marketing": 17, "Sales": 15}
nodes = pd.DataFrame(
    {NODE: range(sum(team_sizes.values())), TEAM: [team for team, size in team_sizes.items() for _ in range(size)]}
)

# Intra-team edges (dense within each team), then sparse cross-team bridges
edge_rows = []
for team in team_sizes:
    members = nodes.loc[nodes[TEAM] == team, NODE].tolist()
    for i, a in enumerate(members):
        for b in members[i + 1 :]:
            if np.random.random() < 0.3:
                edge_rows.append((a, b, WITHIN))
for a, b in [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]:
    edge_rows.append((a, b, BRIDGE))
df = pd.DataFrame(edge_rows, columns=[SOURCE, TARGET, LINK])

# Plot: reads only df, nodes and the constants above
teams = list(nodes[TEAM].unique())
index = {node: i for i, node in enumerate(nodes[NODE])}
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
is_bridge = (df[LINK] == BRIDGE).to_numpy()

# Force-directed layout (Fruchterman-Reingold)
n = len(nodes)
positions = np.random.rand(n, 2) * 2 - 1
k = 0.5
iterations = 200

for iteration in range(iterations):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            repulsive = (k * k / dist) * (diff / dist)
            displacement[i] += repulsive
            displacement[j] -= repulsive
    for s_i, t_i in zip(src, tgt, strict=True):
        diff = positions[s_i] - positions[t_i]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive = (dist * dist / k) * (diff / dist)
        displacement[s_i] -= attractive
        displacement[t_i] += attractive
    temperature = 1 - iteration / iterations
    for i in range(n):
        d = np.linalg.norm(displacement[i])
        if d > 0:
            positions[i] += (displacement[i] / d) * min(d, 0.15 * temperature)

# Normalize positions to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05
nodes["x"] = positions[:, 0]
nodes["y"] = positions[:, 1]

# Node degrees
nodes["degree"] = np.bincount(np.concatenate([src, tgt]), minlength=n)
nodes["size"] = 16 + nodes["degree"] * 2
hub_cut = nodes["degree"].nlargest(5).min()  # label only the few best-connected nodes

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
p.outline_line_alpha = 0

# Edges — within-team edges subtle and thin, bridges amber and dashed
within, bridge = ~is_bridge, is_bridge
p.segment(
    x0=positions[src[within], 0],
    y0=positions[src[within], 1],
    x1=positions[tgt[within], 0],
    y1=positions[tgt[within], 1],
    line_color=INK_SOFT,
    line_alpha=0.22,
    line_width=1.5,
)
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

# Nodes — one renderer per team for legend and hover
node_renderers = []
for i, team in enumerate(teams):
    renderer = p.scatter(
        x="x",
        y="y",
        size="size",
        source=ColumnDataSource(nodes[nodes[TEAM] == team]),
        fill_color=IMPRINT_PALETTE[i],
        fill_alpha=0.9,
        line_color=PAGE_BG,
        line_width=2,
        legend_label=team,
    )
    node_renderers.append(renderer)

# Hover tool scoped to node renderers
p.add_tools(
    HoverTool(
        renderers=node_renderers, tooltips=[(TEAM, f"@{{{TEAM}}}"), (NODE, f"@{{{NODE}}}"), ("Connections", "@degree")]
    )
)

# Spotlight — draw a glow ring around the single highest-degree hub node
top = nodes.loc[nodes["degree"].idxmax()]
p.scatter(
    x=[top["x"]],
    y=[top["y"]],
    size=[top["size"] + 20],
    fill_color=None,
    line_color=ANYPLOT_AMBER,
    line_width=4,
    line_alpha=0.85,
)

# Hub labels — only the best-connected nodes, to avoid label crowding
hubs = nodes[nodes["degree"] >= hub_cut].assign(label=lambda t: np.where(t[NODE] == top[NODE], "Top Hub", "Hub"))
p.text(
    x=hubs["x"],
    y=hubs["y"] + 0.065,
    text=hubs["label"],
    text_font_size="32pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="bottom",
    text_color=INK,
)

# Legend — inside plot frame, top-left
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
p.legend.glyph_height = 32
p.legend.glyph_width = 32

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
