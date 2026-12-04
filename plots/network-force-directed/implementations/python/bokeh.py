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
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one position per team, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # bridge edges and the top-hub ring (outside the categorical pool)

# Canvas
W, H = 3200, 1800

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source team"  # role: source_group
TARGET_GROUP = "Target team"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
np.random.seed(42)
team_names = ["Engineering", "Marketing", "Sales"]
team_sizes = [18, 17, 15]
team_ends = np.cumsum(team_sizes)
team_starts = team_ends - team_sizes
edges = []
for start, end in zip(team_starts, team_ends, strict=True):
    for i in range(start, end):
        for j in range(i + 1, end):
            if np.random.random() < 0.3:
                edges.append((i, j))
edges += [(0, 18), (5, 20), (10, 25), (18, 35), (22, 40), (30, 45), (8, 38), (15, 48)]
team_of = {i: team_names[t] for t, (a, b) in enumerate(zip(team_starts, team_ends, strict=True)) for i in range(a, b)}
df = pd.DataFrame(
    {
        SOURCE: [s for s, _ in edges],
        TARGET: [t for _, t in edges],
        SOURCE_GROUP: [team_of[s] for s, _ in edges],
        TARGET_GROUP: [team_of[t] for _, t in edges],
    }
)

# Plot: reads only df and the constants above
node_ids = sorted(set(df[SOURCE]) | set(df[TARGET]))
index = {node: i for i, node in enumerate(node_ids)}
team_by_node = {
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
}
teams = list(dict.fromkeys(team_by_node[node] for node in node_ids))
is_bridge = (df[SOURCE_GROUP] != df[TARGET_GROUP]).to_numpy()
src = df[SOURCE].map(index).to_numpy()
tgt = df[TARGET].map(index).to_numpy()
n = len(node_ids)
degree = np.bincount(np.concatenate([src, tgt]), minlength=n)

# Force-directed layout (Fruchterman-Reingold, seeded above)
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
    for a, b in zip(src, tgt, strict=True):
        diff = positions[a] - positions[b]
        dist = max(np.linalg.norm(diff), 0.01)
        attractive = (dist * dist / k) * (diff / dist)
        displacement[a] -= attractive
        displacement[b] += attractive
    temperature = 1 - iteration / iterations
    for i in range(n):
        d = np.linalg.norm(displacement[i])
        if d > 0:
            positions[i] += (displacement[i] / d) * min(d, 0.15 * temperature)

# Normalize positions to [0.05, 0.95]
pos_min = positions.min(axis=0)
pos_max = positions.max(axis=0)
positions = (positions - pos_min) / (pos_max - pos_min + 1e-6) * 0.9 + 0.05

# Node size encodes degree
node_size = 16 + degree * 2
top_hub = int(np.argmax(degree))
hubs = np.flatnonzero(degree >= degree.max() - 1)

# Figure — canonical 3200×1800 landscape, toolbar disabled for correct PNG dimensions
border = {"left": 50, "right": 50, "top": 110, "bottom": 50}
p = figure(
    width=W,
    height=H,
    title="network-force-directed · python · bokeh · anyplot.ai",
    x_range=(-0.05, 1.05),
    y_range=(-0.05, 1.05),
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_bottom=border["bottom"],
    min_border_left=border["left"],
    min_border_top=border["top"],
    min_border_right=border["right"],
)
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

# Edges: within-team ones faint and thin, cross-team bridges amber and dashed
within = ~is_bridge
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
    x0=positions[src[is_bridge], 0],
    y0=positions[src[is_bridge], 1],
    x1=positions[tgt[is_bridge], 0],
    y1=positions[tgt[is_bridge], 1],
    line_color=ANYPLOT_AMBER,
    line_alpha=0.75,
    line_width=3.0,
    line_dash="dashed",
)

# Nodes — one renderer per team for hover
node_renderers = []
for t, team in enumerate(teams):
    members = [i for i, node in enumerate(node_ids) if team_by_node[node] == team]
    source = ColumnDataSource(
        data={
            "x": positions[members, 0],
            "y": positions[members, 1],
            "size": node_size[members],
            "degree": degree[members],
            "node_id": [node_ids[i] for i in members],
            "team": [team] * len(members),
        }
    )
    node_renderers.append(
        p.scatter(
            x="x",
            y="y",
            size="size",
            source=source,
            fill_color=IMPRINT_PALETTE[t % len(IMPRINT_PALETTE)],
            fill_alpha=0.9,
            line_color=PAGE_BG,
            line_width=2,
        )
    )
p.add_tools(
    HoverTool(
        renderers=node_renderers, tooltips=[("Team", "@team"), ("Node ID", "@node_id"), ("Connections", "@degree")]
    )
)

# Spotlight — amber ring around the single best-connected node
p.scatter(
    x=[positions[top_hub, 0]],
    y=[positions[top_hub, 1]],
    size=[node_size[top_hub] + 20],
    fill_color=None,
    line_color=ANYPLOT_AMBER,
    line_width=4,
    line_alpha=0.85,
)

# Hub labels: each goes to the side of its node where it touches no node and no other label
LABEL_PT = 32
label_px = LABEL_PT * 4 / 3
x_px = (W - border["left"] - border["right"]) / 1.1  # pixels per data unit
y_px = (H - border["top"] - border["bottom"]) / 1.1
node_xy = positions * [x_px, y_px]
node_r = node_size / 2 + 3
placed = []
for hub in hubs:
    text = "Top Hub" if hub == top_hub else "Hub"
    w_px, h_px = len(text) * label_px * 0.62, label_px * 1.1
    reach = node_size[hub] / 2 + 14
    best = None
    for dx, dy in [(0, 1), (0, -1), (-1, 0), (1, 0), (-1, 1), (1, 1), (-1, -1), (1, -1)]:
        cx = node_xy[hub, 0] + dx * (reach + w_px / 2)
        cy = node_xy[hub, 1] + dy * (reach + h_px / 2)
        nearest_x = np.clip(node_xy[:, 0], cx - w_px / 2, cx + w_px / 2)
        nearest_y = np.clip(node_xy[:, 1], cy - h_px / 2, cy + h_px / 2)
        gap = np.hypot(node_xy[:, 0] - nearest_x, node_xy[:, 1] - nearest_y) - node_r
        cost = np.clip(14 - gap, 0, None).sum()
        cost += sum(
            14 for ox, oy, ow, oh in placed if abs(cx - ox) < (w_px + ow) / 2 + 8 and abs(cy - oy) < (h_px + oh) / 2 + 8
        )
        if best is None or cost < best[0]:
            best = (cost, cx, cy)
    placed.append((best[1], best[2], w_px, h_px))
    p.text(
        x=[best[1] / x_px],
        y=[best[2] / y_px],
        text=[text],
        text_font_size=f"{LABEL_PT}pt",
        text_font_style="bold",
        text_align="center",
        text_baseline="middle",
        text_color=INK,
    )

# Legends: empty renderers carry fixed-size keys, because a field-sized marker would draw a speck
key_px = 36
team_items = []
for t, team in enumerate(teams):
    key = p.scatter(
        x=[-9],
        y=[-9],
        size=key_px,
        fill_color=IMPRINT_PALETTE[t % len(IMPRINT_PALETTE)],
        fill_alpha=0.9,
        line_color=PAGE_BG,
    )
    team_items.append(LegendItem(label=team, renderers=[key]))
bridge_key = p.line(x=[-9, -8], y=[-9, -8], line_color=ANYPLOT_AMBER, line_width=5, line_dash="dashed")
ring_key = p.scatter(x=[-9], y=[-9], size=key_px, fill_color=None, line_color=ANYPLOT_AMBER, line_width=4)
team_items += [
    LegendItem(label="Cross-team link", renderers=[bridge_key]),
    LegendItem(label="Top hub", renderers=[ring_key]),
]

for items, title, where in [(team_items, "Teams", "top_right")]:
    legend = Legend(
        items=items,
        title=title,
        location=where,
        label_text_font_size="34pt",
        title_text_font_size="34pt",
        label_text_color=INK_SOFT,
        title_text_color=INK,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.95,
        border_line_color=INK_SOFT,
        border_line_alpha=0.4,
        spacing=12,
        padding=20,
        margin=28,
        glyph_height=64,
        glyph_width=64,
        label_standoff=16,
    )
    p.add_layout(legend, "center")

# Caption: what node size encodes
p.add_layout(
    Label(
        x=border["left"] + 20,
        y=border["bottom"] + 20,
        x_units="screen",
        y_units="screen",
        text=f"Node size = number of connections ({degree.min()} to {degree.max()})",
        text_font_size="32pt",
        text_color=INK_SOFT,
        text_baseline="bottom",
    )
)

# Save HTML (interactive artifact)
output_file(f"plot-{THEME}.html", title="network-force-directed · python · bokeh · anyplot.ai")
save(p)

# Screenshot via headless Chrome — CDP sets exact viewport (set_window_size alone is insufficient)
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
