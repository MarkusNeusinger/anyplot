""" anyplot.ai
maze-circular: Circular Maze Puzzle
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: entry takes position 1, the goal position 5
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
entry_color = IMPRINT_PALETTE[0]
goal_color = IMPRINT_PALETTE[4]
wall_color = INK
wall_width = 5

# Data: replace these parameters to generate another maze
SEED = 42
DIFFICULTY = "medium"  # easy=5 rings, medium=7 rings, hard=9 rings
rng = np.random.default_rng(SEED)
rings = {"easy": 5, "medium": 7, "hard": 9}[DIFFICULTY]
# Each ring holds as many sectors as the ring inside it or twice as many: 8, 8, 16, 16, 32, 32, 32
sectors_per_ring = [min(8 * 2 ** (r // 2), 32) for r in range(rings)]

# A wall piece is named by what it separates: ("radial", ring, sector) stands on the clockwise side of a
# cell, ("arc", ring, sector) on the inner side of a cell. An inner arc belongs to exactly one cell, so
# an opening through it is one cell wide and joins exactly that cell and one cell of the ring inside.
opened = set()

# Spanning tree over the cells (iterative backtracker): every cell is reached, no loop, so one route
visited = {(0, 0)}
stack = [(0, 0)]
while stack:
    ring, sector = stack[-1]
    n_sec = sectors_per_ring[ring]
    neighbors = [
        ((ring, (sector + 1) % n_sec), ("radial", ring, sector)),
        ((ring, (sector - 1) % n_sec), ("radial", ring, (sector - 1) % n_sec)),
    ]
    if ring > 0:
        inner_sector = sector * sectors_per_ring[ring - 1] // n_sec
        neighbors.append(((ring - 1, inner_sector), ("arc", ring, sector)))
    if ring < rings - 1:
        split = sectors_per_ring[ring + 1] // n_sec
        for outer_sector in range(sector * split, (sector + 1) * split):
            neighbors.append(((ring + 1, outer_sector), ("arc", ring + 1, outer_sector)))

    unvisited = [(cell, wall) for cell, wall in neighbors if cell not in visited]
    if unvisited:
        next_cell, wall = unvisited[rng.integers(len(unvisited))]
        opened.add(wall)
        visited.add(next_cell)
        stack.append(next_cell)
    else:
        stack.pop()

# The goal ring has one opening, into one sector of the innermost ring; the entry is one sector of the outer ring
goal_sector = int(rng.integers(sectors_per_ring[0]))
opened.add(("arc", 0, goal_sector))
entry_sector = 0

# Plot
# Figure — 2400×2400 square canvas for circular maze
p = figure(
    width=2400,
    height=2400,
    title="maze-circular · python · bokeh · anyplot.ai",
    x_range=(-1.20, 1.20),
    y_range=(-1.20, 1.20),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    match_aspect=True,
    min_border_bottom=60,
    min_border_left=60,
    min_border_top=130,
    min_border_right=60,
)

# Hide axes, grid, and figure outline
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

# Title
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.align = "center"
p.title.text_color = INK

# Ring radii from center hub to outer boundary
ring_radii = np.linspace(0.12, 0.95, rings + 1)

# Draw the walls that stay closed: an inner arc and a clockwise radial wall per cell (the innermost
# arcs form the goal ring, with one opening)
wall_xs, wall_ys = [], []
for r in range(rings):
    n_sec = sectors_per_ring[r]
    sector_angle = 2 * np.pi / n_sec
    inner_radius = ring_radii[r]
    outer_radius = ring_radii[r + 1]

    for s in range(n_sec):
        start_angle = s * sector_angle
        end_angle = (s + 1) * sector_angle

        if ("arc", r, s) not in opened:
            arc_pts = np.linspace(start_angle, end_angle, 40)
            wall_xs.append(inner_radius * np.cos(arc_pts))
            wall_ys.append(inner_radius * np.sin(arc_pts))

        if ("radial", r, s) not in opened:
            wall_xs.append([inner_radius * np.cos(end_angle), outer_radius * np.cos(end_angle)])
            wall_ys.append([inner_radius * np.sin(end_angle), outer_radius * np.sin(end_angle)])
p.multi_line(wall_xs, wall_ys, line_width=wall_width, line_color=wall_color)

# Outer boundary circle with entry gap, drawn heavier than the interior walls
outer_r = ring_radii[-1]
outer_n = sectors_per_ring[-1]
entry_start_angle = entry_sector * (2 * np.pi / outer_n)
entry_end_angle = (entry_sector + 1) * (2 * np.pi / outer_n)

boundary_pts = np.linspace(entry_end_angle, entry_start_angle + 2 * np.pi, 360)
p.line(outer_r * np.cos(boundary_pts), outer_r * np.sin(boundary_pts), line_width=wall_width + 4, line_color=wall_color)

# Goal disc sits inside the goal ring
theta = np.linspace(0, 2 * np.pi, 120)

# Center goal circle — ColumnDataSource enables HoverTool tooltip
goal_r = ring_radii[0] * 0.65
goal_source = ColumnDataSource(
    data={
        "xs": [list(goal_r * np.cos(theta))],
        "ys": [list(goal_r * np.sin(theta))],
        "label": ["GOAL — navigate here to win!"],
    }
)
goal_renderer = p.patches(
    xs="xs", ys="ys", fill_color=goal_color, line_color=wall_color, line_width=3, source=goal_source
)
goal_hover = HoverTool(renderers=[goal_renderer], tooltips=[("", "@label")])
p.add_tools(goal_hover)

p.add_layout(
    Label(x=0, y=-0.01, text="★", text_font_size="28pt", text_align="center", text_baseline="middle", text_color=INK)
)

# Entry triangle marker — ColumnDataSource enables HoverTool tooltip
entry_angle = (entry_start_angle + entry_end_angle) / 2
entry_x = 1.04 * np.cos(entry_angle)
entry_y = 1.04 * np.sin(entry_angle)
entry_source = ColumnDataSource(
    data={
        "x": [entry_x],
        "y": [entry_y],
        "angle": [entry_angle + np.pi / 2],  # triangle points inward, towards the centre
        "label": ["START — begin your journey here!"],
    }
)
entry_renderer = p.scatter(
    x="x",
    y="y",
    marker="triangle",
    size=30,
    fill_color=entry_color,
    line_color=wall_color,
    angle="angle",
    source=entry_source,
)
entry_hover = HoverTool(renderers=[entry_renderer], tooltips=[("", "@label")])
p.add_tools(entry_hover)

p.add_layout(
    Label(
        x=entry_x * 1.09,
        y=entry_y * 1.09,
        text="START",
        text_font_size="28pt",
        text_align="center",
        text_baseline="middle",
        text_color=entry_color,
        text_font_style="bold",
    )
)

# Difficulty annotation below the maze
p.add_layout(
    Label(
        x=0,
        y=-1.10,
        text=f"{rings} rings · {DIFFICULTY}",
        text_font_size="28pt",
        text_align="center",
        text_baseline="middle",
        text_color=INK_SOFT,
        text_font_style="italic",
    )
)

# Save HTML catalog artifact
output_file(f"plot-{THEME}.html", title="Circular Maze Puzzle")
save(p)

# Screenshot via headless Chrome (Selenium — export_png not available in CI)
W, H = 2400, 2400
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
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Force page background to match PAGE_BG — prevents thin lighter border in dark theme screenshots
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    f"document.documentElement.style.background='{PAGE_BG}';document.body.style.background='{PAGE_BG}';"
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
