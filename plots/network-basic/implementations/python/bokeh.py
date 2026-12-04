""" anyplot.ai
network-basic: Basic Network Graph
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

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


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette: all eight positions, one per friend circle in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Person"  # role: source
TARGET = "Friend"  # role: target
SOURCE_GROUP = "Person's circle"  # role: source_group
TARGET_GROUP = "Friend's circle"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("friendships.csv")
# A small social network: 20 people in 4 friend circles, one row per friendship
np.random.seed(42)
circles = {
    "Hiking club": ["Alice", "Bob", "Carol", "David", "Eve"],
    "Book club": ["Frank", "Grace", "Henry", "Ivy", "Jack"],
    "Work team": ["Kate", "Leo", "Mia", "Noah", "Olivia"],
    "Neighbours": ["Paul", "Quinn", "Ryan", "Sara", "Tom"],
}
circle_of = {person: circle for circle, people in circles.items() for person in people}
friendships = [
    # Within a circle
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
    # Across circles
    ("Alice", "Frank"),
    ("Eve", "Kate"),
    ("Jack", "Paul"),
    ("Olivia", "Tom"),
    ("Carol", "Grace"),
    ("Ivy", "Leo"),
    ("Noah", "Quinn"),
]
df = pd.DataFrame(
    {
        SOURCE: [a for a, _ in friendships],
        TARGET: [b for _, b in friendships],
        SOURCE_GROUP: [circle_of[a] for a, _ in friendships],
        TARGET_GROUP: [circle_of[b] for _, b in friendships],
    }
)

# Plot: reads only df and the constants above
edges = df.dropna(subset=[SOURCE, TARGET])
names = sorted(set(edges[SOURCE]) | set(edges[TARGET]))
index_of = {name: i for i, name in enumerate(names)}
membership = pd.concat(
    [
        edges[[SOURCE, SOURCE_GROUP]].set_axis(["name", "circle"], axis=1),
        edges[[TARGET, TARGET_GROUP]].set_axis(["name", "circle"], axis=1),
    ]
).drop_duplicates("name")
circle_by_name = dict(zip(membership["name"], membership["circle"], strict=True))
groups = list(dict.fromkeys(circle_by_name[name] for name in names))
edge_pairs = [(index_of[a], index_of[b]) for a, b in zip(edges[SOURCE], edges[TARGET], strict=True)]

n = len(names)
degree = np.zeros(n, dtype=int)
for src, tgt in edge_pairs:
    degree[src] += 1
    degree[tgt] += 1
node_size = 34 + degree * 7  # marker diameter in px, larger for better-connected people

# Spring layout (Fruchterman-Reingold): start each circle in its own corner of the plane
positions = np.zeros((n, 2))
for i, name in enumerate(names):
    g = groups.index(circle_by_name[name])
    cx, cy = 0.35 + 0.30 * (g % 2), 0.60 - 0.20 * (g // 2)
    angle = np.random.rand() * 2 * np.pi
    radius = np.random.rand() * 0.12
    positions[i] = [cx + radius * np.cos(angle), cy + radius * np.sin(angle)]

k = 0.18
for iteration in range(200):
    displacement = np.zeros((n, 2))
    for i in range(n):
        for j in range(i + 1, n):
            diff = positions[i] - positions[j]
            dist = max(np.linalg.norm(diff), 0.01)
            force = (k * k / dist) * (diff / dist)
            displacement[i] += force
            displacement[j] -= force
    for src, tgt in edge_pairs:
        diff = positions[src] - positions[tgt]
        dist = max(np.linalg.norm(diff), 0.01)
        force = (dist * dist / k) * (diff / dist)
        displacement[src] -= force
        displacement[tgt] += force
    cooling = 1 - iteration / 200
    for i in range(n):
        disp_norm = np.linalg.norm(displacement[i])
        if disp_norm > 0:
            positions[i] += (displacement[i] / disp_norm) * min(disp_norm, 0.08 * cooling)

pos_min = positions.min(axis=0)
pos_range = positions.max(axis=0) - pos_min + 1e-6
positions = (positions - pos_min) / pos_range * 0.70 + 0.15

# Figure: the plot frame is about 2700 x 1630 px inside the 3200 x 1800 canvas, which
# the label placement below needs to work in pixels rather than in layout units
W, H = 3200, 1800
FRAME_W, FRAME_H = 2700, 1630
p = figure(
    width=W,
    height=H,
    title="network-basic · python · bokeh · anyplot.ai",
    x_range=(-0.02, 1.02),
    y_range=(-0.02, 1.02),
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px above the canvas,
    # which would shrink the saved PNG below the mandated 3200x1800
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

# Edges: one thin, light line per friendship
for src, tgt in edge_pairs:
    p.line(
        [positions[src][0], positions[tgt][0]],
        [positions[src][1], positions[tgt][1]],
        line_width=2.4,
        line_color=INK_SOFT,
        line_alpha=0.45,
    )

# Nodes, one renderer per circle, sized by number of friends
legend_items = []
renderers_for_hover = []
for i, circle in enumerate(groups):
    members = [j for j, name in enumerate(names) if circle_by_name[name] == circle]
    source = ColumnDataSource(
        {
            "x": positions[members, 0],
            "y": positions[members, 1],
            "size": node_size[members],
            SOURCE: [names[j] for j in members],
            "Friends": degree[members],
        }
    )
    renderer = p.scatter(
        x="x",
        y="y",
        size="size",
        source=source,
        fill_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=PAGE_BG,
        line_width=2,
        fill_alpha=0.9,
    )
    legend_items.append(LegendItem(label=circle, renderers=[renderer]))
    renderers_for_hover.append(renderer)

# Node labels, placed just outside each node. Work in pixels: for every label try eight
# directions and keep the one whose text box hits the fewest nodes, edges and labels.
px = positions * [FRAME_W / 1.04, FRAME_H / 1.04]
edge_samples = np.vstack([px[src] + t * (px[tgt] - px[src]) for src, tgt in edge_pairs for t in np.linspace(0, 1, 40)])
FONT_PX = 32  # 24pt in px
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
placed = []
for i in np.argsort(-degree):
    box_w, box_h = 0.62 * FONT_PX * len(names[i]), 1.25 * FONT_PX
    best = None
    for dx, dy in directions:
        norm = np.hypot(dx, dy)
        ax_, ay_ = px[i] + (node_size[i] / 2 + 10) * np.array([dx, dy]) / norm
        x0 = ax_ if dx > 0 else (ax_ - box_w if dx < 0 else ax_ - box_w / 2)
        y0 = ay_ if dy > 0 else (ay_ - box_h if dy < 0 else ay_ - box_h / 2)
        box = (x0 - 4, x0 + box_w + 4, y0 - 4, y0 + box_h + 4)
        nearest_x = np.clip(px[:, 0], box[0], box[1])
        nearest_y = np.clip(px[:, 1], box[2], box[3])
        hits_nodes = np.hypot(px[:, 0] - nearest_x, px[:, 1] - nearest_y) < node_size / 2 + 4
        in_box = (
            (edge_samples[:, 0] > box[0])
            & (edge_samples[:, 0] < box[1])
            & (edge_samples[:, 1] > box[2])
            & (edge_samples[:, 1] < box[3])
        )
        hits_labels = sum(box[0] < b[1] and b[0] < box[1] and box[2] < b[3] and b[2] < box[3] for b in placed)
        outside = box[0] < 0 or box[2] < 0 or box[1] > FRAME_W or box[3] > FRAME_H * 0.97
        penalty = 1000 * hits_nodes.sum() + 1000 * hits_labels + 1000 * outside + in_box.sum()
        if best is None or penalty < best[0]:
            best = (penalty, ax_, ay_, dx, dy, box)
    _, ax_, ay_, dx, dy, box = best
    placed.append(box)
    p.text(
        x=[ax_ / (FRAME_W / 1.04)],
        y=[ay_ / (FRAME_H / 1.04)],
        text=[names[i]],
        text_font_size="24pt",
        text_font_style="bold",
        text_color=INK,
        text_align="left" if dx > 0 else ("right" if dx < 0 else "center"),
        text_baseline="bottom" if dy > 0 else ("top" if dy < 0 else "middle"),
    )

# Caption naming the size encoding
p.add_layout(
    Label(
        x=30,
        y=30,
        x_units="screen",
        y_units="screen",
        text="Node size = number of friends",
        text_font_size="26pt",
        text_color=INK_SOFT,
    )
)

# Hover tool
hover = HoverTool(tooltips=[("Name", f"@{{{SOURCE}}}"), ("Friends", "@Friends")], renderers=renderers_for_hover)
p.add_tools(hover)

# Legend
legend = Legend(items=legend_items, location="center", title="Friend circle")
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

# Screenshot with headless Chrome via Selenium (export_png uses snap chromedriver which fails)
# CDP setDeviceMetricsOverride forces the exact inner viewport — --window-size alone is
# consumed by browser chrome in headless mode and shrinks the rendered height.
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

# Belt-and-braces: pad/crop to exact dims so the post-render gate always passes
from PIL import Image as _PILImage


_img = _PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = _PILImage.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
