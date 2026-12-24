""" anyplot.ai
map-street-network: City Street Network Map by Road Class
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, MetricLength, ScaleBar, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Road classes from the lowest to the highest: the width grows with the class, and higher classes draw on top
ROAD_WIDTHS = {"residential": 2.6, "tertiary": 5.5, "secondary": 9.0, "primary": 14.0}
# Semantic exception of the Imprint palette: water is blue, parks are green, both kept quiet by alpha
AREA_COLORS = {"water": "#4467A3", "park": "#009E73"}
STREET_COLOR = INK  # one street color for every class, standing apart from the area fills

# Columns: set these to your table's column names
FEATURE_ID = "feature_id"  # role: feature_id
VERTEX_ORDER = "vertex_order"  # role: vertex_order
X_M = "East (m)"  # role: x_m
Y_M = "North (m)"  # role: y_m
FEATURE_CLASS = "Feature class"  # role: feature_class

# Data: replace this block with your own table, for example df = pd.read_csv("streets.csv")
# An invented riverside town with a stadium park and sports fields, 3 km by 3 km, fixed seed
rng = np.random.default_rng(42)
extent = 3000.0
center = np.array([1150.0, 1850.0])
ring_r = 430.0
river_half = 65.0
stadium_c, stadium_ab = np.array([430.0, 1880.0]), np.array([270.0, 190.0])
fields_x = (1060.0, 1540.0)
grid_park = (1900.0, 2100.0, 2190.0, 2450.0)


def river_y(x):
    return 860.0 - 0.11 * x + 55.0 * np.sin(x / 360.0)


def in_areas(p):
    """True where a point lies in the river band, a park or the old town inside the ring."""
    near_river = abs(p[1] - river_y(p[0])) < river_half + 30
    in_stadium = np.sum(((p - stadium_c) / (stadium_ab + 25)) ** 2) < 1
    bank = river_y(p[0]) + river_half
    in_fields = fields_x[0] - 20 < p[0] < fields_x[1] + 20 and p[1] < bank + 250
    in_grid_park = grid_park[0] < p[0] < grid_park[1] and grid_park[2] < p[1] < grid_park[3]
    inside_ring = np.hypot(*(p - center)) < ring_r + 25
    return near_river or in_stadium or in_fields or in_grid_park or inside_ring


def lattice_runs(origin, du, dv, nu, nv, angle, jitter, keep):
    """Streets of a rotated lattice, up to four blocks long; a street ends where an edge is not kept."""
    rot = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    grid = np.stack(np.meshgrid(np.arange(nu) * du, np.arange(nv) * dv, indexing="ij"), axis=-1)
    nodes = origin + grid @ rot.T + rng.normal(0, jitter, (nu, nv, 2))
    runs = []
    for axis, lines in ((0, nodes.transpose(1, 0, 2)), (1, nodes)):
        for k, line in enumerate(lines):
            run = [line[0]]
            for a, b in zip(line[:-1], line[1:], strict=True):
                kept = keep(a) and keep(b) and keep((a + b) / 2)
                if kept:
                    run.append(b)
                if (not kept or len(run) == 5) and len(run) > 1:
                    runs.append((axis, k, np.array(run)))
                if not kept or len(run) == 5:
                    run = [b]
            if len(run) > 1:
                runs.append((axis, k, np.array(run)))
    return runs


def on_map(p):
    return 0 <= p[0] <= extent and 0 <= p[1] <= extent


features = []

# Water and parks (areas)
river_x = np.linspace(0, extent, 40)
features.append(
    (
        "water",
        np.column_stack(
            [np.r_[river_x, river_x[::-1]], np.r_[river_y(river_x) + river_half, river_y(river_x[::-1]) - river_half]]
        ),
    )
)
theta = np.linspace(0, 2 * np.pi, 36, endpoint=False)
features.append(("park", stadium_c + np.column_stack([np.cos(theta), np.sin(theta)]) * stadium_ab))
fx = np.linspace(*fields_x, 12)
features.append(
    (
        "park",
        np.column_stack(
            [
                np.r_[fx, fx[::-1]],
                np.r_[river_y(fx) + river_half + 30, np.full(12, river_y(fx).max() + river_half + 240)],
            ]
        ),
    )
)
gx0, gx1, gy0, gy1 = grid_park
features.append(("park", np.array([[gx0, gy0], [gx1, gy0], [gx1, gy1], [gx0, gy1]])))

# Ring road around the old town, and radial main roads leaving it
ring_angles = np.deg2rad(np.arange(0, 360, 5))
ring = center + ring_r * np.column_stack([np.cos(ring_angles), np.sin(ring_angles)])
features.append(("primary", ring[:37]))  # the ring in two halves that share their end vertices
features.append(("primary", np.vstack([ring[36:], ring[:1]])))
for deg in (15, 80, 150, 205, 260, 300):
    heading, point, road = np.deg2rad(deg), ring[deg // 5], [ring[deg // 5]]
    while on_map(point):
        heading += rng.normal(0, 0.012)
        direction = np.array([np.cos(heading), np.sin(heading)])
        to_edge = np.where(direction > 0, extent - point, -point) / np.where(direction == 0, np.inf, direction)
        reach = min(120.0, to_edge.min())
        point = point + reach * direction
        road.append(point)
        if reach < 120.0:
            break
    features.append(("primary", np.array(road)))

# Stadium avenue: the third bridge, running south from the grid quarter across the river
features.append(
    ("secondary", np.column_stack([np.full(16, 2600.0), np.linspace(1150, river_y(2600.0) - river_half - 60, 16)]))
)
# Bank road along the south shore
bank_x = np.linspace(0, extent, 31)
features.append(("secondary", np.column_stack([bank_x, river_y(bank_x) - river_half - 60])))

# Rectangular grid quarter in the east
for _axis, k, run in lattice_runs(
    np.array([1800.0, 1150.0]), 100, 130, 12, 11, 0.0, 0.0, lambda p: on_map(p) and not in_areas(p) and p[0] >= 1799
):
    road_class = "secondary" if k % 4 == 1 else "tertiary" if k % 2 == 1 else "residential"
    features.append((road_class, run))

# Looser, slightly rotated quarter in the west and north
for _axis, k, run in lattice_runs(
    np.array([-60.0, 820.0]),
    95,
    115,
    21,
    21,
    np.deg2rad(7),
    5.0,
    lambda p: on_map(p) and not in_areas(p) and p[0] < 1760 and p[1] > river_y(p[0]) + river_half + 30,
):
    features.append(("tertiary" if k % 5 == 2 else "residential", run))

# South bank quarter, rotated the other way
for axis, k, run in lattice_runs(
    np.array([-40.0, -40.0]),
    120,
    92,
    28,
    10,
    np.deg2rad(-9),
    4.0,
    lambda p: on_map(p) and p[0] < 2480 and p[1] < river_y(p[0]) - river_half - 60,
):
    features.append(("tertiary" if axis == 1 and k % 6 == 3 else "residential", run))

# Irregular old town inside the ring: short, bent lanes on a jittered lattice
step, half = 80.0, 5
old_nodes = (
    center
    + (np.stack(np.meshgrid(np.arange(-half, half + 1), np.arange(-half, half + 1), indexing="ij"), axis=-1) * step)
    @ np.array([[np.cos(0.21), -np.sin(0.21)], [np.sin(0.21), np.cos(0.21)]]).T
    + rng.normal(0, 18, (2 * half + 1, 2 * half + 1, 2))
)
inside = np.hypot(*(old_nodes - center).transpose(2, 0, 1)) < ring_r - 30
for i in range(2 * half + 1):
    for j in range(2 * half + 1):
        for di, dj in ((1, 0), (0, 1)):
            ni, nj = i + di, j + dj
            if ni > 2 * half or nj > 2 * half or not (inside[i, j] and inside[ni, nj]):
                continue
            main_lane = (dj == 0 and j == half) or (di == 0 and i == half)
            if not main_lane and rng.random() < 0.22:
                continue
            a, b = old_nodes[i, j], old_nodes[ni, nj]
            normal = np.array([a[1] - b[1], b[0] - a[0]]) / np.hypot(*(b - a))
            bend = (a + b) / 2 + normal * rng.normal(0, 11)
            features.append(("tertiary" if main_lane else "residential", np.array([a, bend, b])))
# Lanes that join the old town to the ring road share the ring's vertices
for node in old_nodes[inside]:
    if np.hypot(*(node - center)) > ring_r - 120 and rng.random() < 0.45:
        nearest = ring[np.argmin(np.hypot(*(ring - node).T))]
        features.append(("residential", np.array([node, (node + nearest) / 2 + rng.normal(0, 6, 2), nearest])))

df = pd.DataFrame(
    [
        {FEATURE_ID: 1000 + fid, VERTEX_ORDER: order, X_M: round(x, 1), Y_M: round(y, 1), FEATURE_CLASS: cls}
        for fid, (cls, pts) in enumerate(features)
        for order, (x, y) in enumerate(pts)
    ]
)

# Plot: reads only df and the constants above
shapes = (
    df.sort_values([FEATURE_ID, VERTEX_ORDER])
    .groupby(FEATURE_ID, sort=False)
    .agg(xs=(X_M, list), ys=(Y_M, list), cls=(FEATURE_CLASS, "first"))
)
# Every class that is not a known area is a street; an unknown road class draws thinnest, below the known ones
area_classes = [c for c in AREA_COLORS if c in set(shapes["cls"])]
unknown_roads = [c for c in shapes["cls"].unique() if c not in AREA_COLORS and c not in ROAD_WIDTHS]
road_classes = unknown_roads + [c for c in ROAD_WIDTHS if c in set(shapes["cls"])]
n_streets = int(shapes["cls"].isin(road_classes).sum())
x_span = df[X_M].max() - df[X_M].min()
y_span = df[Y_M].max() - df[Y_M].min()

title = "Riverside Sports Town · map-street-network · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

p = figure(
    width=2400,
    height=2400,
    match_aspect=True,
    aspect_scale=1,
    toolbar_location=None,
    min_border_left=60,
    min_border_right=40,
    min_border_top=60,
    min_border_bottom=60,
)
p.x_range.range_padding = 0.02
p.y_range.range_padding = 0.02

legend_items = []
for area in area_classes:
    rows = shapes[shapes["cls"] == area]
    color = AREA_COLORS[area]
    renderer = p.patches(
        xs="xs",
        ys="ys",
        source=ColumnDataSource(rows),
        fill_color=color,
        fill_alpha=0.30,
        line_color=color,
        line_alpha=0.55,
        line_width=2,
    )
    legend_items.append((area.capitalize(), [renderer]))

road_renderers = []
for road in road_classes:
    rows = shapes[shapes["cls"] == road]
    renderer = p.multi_line(
        xs="xs",
        ys="ys",
        source=ColumnDataSource(rows),
        line_color=STREET_COLOR,
        line_width=ROAD_WIDTHS.get(road, min(ROAD_WIDTHS.values())),
        line_cap="round",
        line_join="round",
    )
    road_renderers.append(renderer)
    legend_items.insert(0, (road.capitalize(), [renderer]))

p.add_tools(HoverTool(renderers=road_renderers, tooltips=[(FEATURE_CLASS, "@cls")], line_policy="nearest"))

# Style: figure-ground map, no axes or grid
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.title.text = title
p.title.text_font_size = title_size
p.title.text_color = INK
p.title.text_font_style = "bold"
p.add_layout(
    Title(
        text=f"An invented town drawn from a fixed random seed · {n_streets} streets over "
        f"{x_span / 1000:.1f} km × {y_span / 1000:.1f} km",
        text_font_size="30pt",
        text_color=INK_SOFT,
        text_font_style="normal",
    ),
    "above",
)

legend = Legend(
    items=legend_items, title="Road class (line width) · Area", location="top_right", orientation="vertical"
)
legend.label_text_font_size = "30pt"
legend.title_text_font_size = "30pt"
legend.label_text_color = INK_SOFT
legend.title_text_color = INK
legend.glyph_height = 40
legend.glyph_width = 90
legend.label_standoff = 16
legend.spacing = 4
legend.padding = 18
legend.margin = 20
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 1.0
legend.border_line_color = INK_SOFT
p.add_layout(legend)

p.add_layout(
    ScaleBar(
        range=p.x_range,
        unit="m",
        dimensional=MetricLength(),
        location="bottom_right",
        bar_length=0.1,
        bar_line_width=7,
        bar_line_color=INK,
        label_text_font_size="30pt",
        label_text_color=INK,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.94,
        border_line_color=INK_SOFT,
        border_line_alpha=1.0,
        padding=22,
        margin=30,
        label_standoff=10,
    )
)

# Save
output_file(f"plot-{THEME}.html", title="map-street-network · bokeh")
save(p)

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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
