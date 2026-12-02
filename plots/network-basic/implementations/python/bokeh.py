"""anyplot.ai
network-basic: Basic Network Graph
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, one per group
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
PERSON = "Person"  # role: nodes
COMMUNITY = "Community"  # role: extra

# Data: replace this block with your own edge list, for example df = pd.read_csv("edges.csv")
# A small social network: 20 people in 4 friend groups, plus a few bridging friendships
nodes = pd.DataFrame(
    {
        PERSON: ["Alice", "Bob", "Carol", "David", "Eve", "Frank", "Grace", "Henry", "Ivy", "Jack"]
        + ["Kate", "Leo", "Mia", "Noah", "Olivia", "Paul", "Quinn", "Ryan", "Sara", "Tom"],
        COMMUNITY: ["Group A"] * 5 + ["Group B"] * 5 + ["Group C"] * 5 + ["Group D"] * 5,
    }
)
friendships = [
    ("Alice", "Bob"),
    ("Alice", "Carol"),
    ("Bob", "Carol"),
    ("Bob", "David"),
    ("Carol", "Eve"),
    ("David", "Eve"),
    ("Frank", "Grace"),
    ("Frank", "Henry"),
    ("Grace", "Ivy"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Ivy", "Jack"),
    ("Kate", "Leo"),
    ("Kate", "Mia"),
    ("Leo", "Noah"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Noah", "Olivia"),
    ("Paul", "Quinn"),
    ("Paul", "Ryan"),
    ("Quinn", "Sara"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(friendships, columns=[SOURCE, TARGET])

# Plot: reads only df, nodes and the constants above
SEED = 42
rng = np.random.default_rng(SEED)
names = list(nodes[PERSON])
index_of = {name: i for i, name in enumerate(names)}
groups = list(nodes[COMMUNITY].unique())
group_idx = np.array([groups.index(g) for g in nodes[COMMUNITY]])
edge_idx = [(index_of[s], index_of[t]) for s, t in zip(df[SOURCE], df[TARGET], strict=True)]
n = len(names)
degrees = np.zeros(n, dtype=int)
for src, tgt in edge_idx:
    degrees[src] += 1
    degrees[tgt] += 1

# Spring layout (Fruchterman-Reingold style), seeded from one start region per group
angles = 2 * np.pi * np.arange(len(groups)) / len(groups) + np.pi / 4
centers = 0.5 + 0.2 * np.column_stack([np.cos(angles), np.sin(angles)])
spread = rng.random(n) * 0.12
theta = rng.random(n) * 2 * np.pi
positions = centers[group_idx] + spread[:, None] * np.column_stack([np.cos(theta), np.sin(theta)])

k = 0.18
iterations = 200
for iteration in range(iterations):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force
    for src, tgt in edge_idx:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force
    cooling = 1 - iteration / iterations
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.08 * cooling)

# Fill the plot area (about 1.65 times wider than tall once the legend column is reserved)
ASPECT = 1.65
pos_min = positions.min(axis=0)
pos_range = positions.max(axis=0) - pos_min + 1e-6
positions = (positions - pos_min) / pos_range
positions[:, 0] = 0.14 + positions[:, 0] * (ASPECT - 0.28)
positions[:, 1] = 0.10 + positions[:, 1] * 0.74

sizes = 34 + degrees * 7

p = figure(
    width=3200,
    height=1800,
    title="network-basic · python · bokeh · anyplot.ai",
    x_range=(0, ASPECT),
    y_range=(0, 1),
    toolbar_location=None,  # the default toolbar would shrink the saved PNG below 3200x1800
    min_border_top=130,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.axis.visible = False
p.grid.visible = False

# Edges: thin and soft so every connection can be followed from node to node
p.multi_line(
    xs=[[positions[s, 0], positions[t, 0]] for s, t in edge_idx],
    ys=[[positions[s, 1], positions[t, 1]] for s, t in edge_idx],
    line_width=2.4,
    line_color=INK_SOFT,
    line_alpha=0.5,
)

# Nodes by group: color by community, size by degree
legend_items = []
node_renderers = []
for gi, group in enumerate(groups):
    members = np.flatnonzero(group_idx == gi)
    source = ColumnDataSource(
        data={
            "x": positions[members, 0],
            "y": positions[members, 1],
            "size": sizes[members],
            "label": [names[m] for m in members],
            "connections": degrees[members],
        }
    )
    renderer = p.scatter(
        x="x",
        y="y",
        size="size",
        source=source,
        fill_color=IMPRINT_PALETTE[gi],
        line_color=PAGE_BG,
        line_width=2,
        fill_alpha=0.95,
    )
    legend_items.append(LegendItem(label=str(group), renderers=[renderer]))
    node_renderers.append(renderer)

# Node labels: greedy 8-direction placement. Each label tries every direction from its
# node and keeps the one that lands farthest from all nodes and already placed labels.
placed_labels = []
rivals_nodes = [tuple(xy) for xy in positions]
CHAR_HALF = 0.0052  # half the width of one 24pt bold character, in plot units
LINE_HALF = 0.011  # half the height of a label line, in plot units
for i in np.argsort(-degrees, kind="stable"):
    x, y = positions[i]
    reach = (sizes[i] / 2 + 16) / 1630
    half_w = CHAR_HALF * len(names[i])
    best_xy, best_dir, best_score = None, None, -1.0
    for angle_deg in (90, 270, 0, 180, 135, 45, 315, 225):
        dx, dy = np.cos(np.radians(angle_deg)), np.sin(np.radians(angle_deg))
        lx, ly = x + reach * dx, y + reach * dy
        if ly > 0.93 and dy > 0:
            continue
        # centre of the text box: it extends away from the anchor along the alignment
        cx = lx + (half_w if dx > 0.25 else (-half_w if dx < -0.25 else 0))
        cy = ly + (LINE_HALF if dy > 0.25 else (-LINE_HALF if dy < -0.25 else 0))
        # distance in box units: how many text boxes apart the centres are
        score = min(max(abs(cx - ox) / (half_w + 0.02), abs(cy - oy) / (LINE_HALF + 0.02)) for ox, oy in rivals_nodes)
        score = min(
            score,
            min(max(abs(cx - ox) / (half_w + w2), abs(cy - oy) / (2 * LINE_HALF)) for ox, oy, w2 in placed_labels)
            if placed_labels
            else score,
        )
        if score > best_score:
            best_score, best_xy, best_dir, best_c = score, (lx, ly), (dx, dy), (cx, cy)
    dx, dy = best_dir
    placed_labels.append((best_c[0], best_c[1], half_w))
    p.text(
        x=[best_xy[0]],
        y=[best_xy[1]],
        text=[names[i]],
        text_font_size="24pt",
        text_font_style="bold",
        text_color=INK,
        text_align="left" if dx > 0.25 else ("right" if dx < -0.25 else "center"),
        text_baseline="bottom" if dy > 0.25 else ("top" if dy < -0.25 else "middle"),
        background_fill_color=PAGE_BG,
        background_fill_alpha=0.7,
    )

p.add_tools(HoverTool(tooltips=[(PERSON, "@label"), ("Connections", "@connections")], renderers=node_renderers))

# Legend
legend = Legend(items=legend_items, location="center", title=COMMUNITY)
legend.title_text_font_size = "36pt"
legend.title_text_color = INK
legend.label_text_font_size = "30pt"
legend.label_text_color = INK_SOFT
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.95
legend.border_line_color = INK_SOFT
legend.border_line_width = 2
legend.padding = 26
legend.spacing = 18
legend.glyph_height = 42
legend.glyph_width = 42
legend.margin = 26
p.add_layout(legend, "right")

# Save the interactive HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
driver.set_window_size(W, H)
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
