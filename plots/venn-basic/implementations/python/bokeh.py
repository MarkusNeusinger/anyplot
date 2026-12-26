"""anyplot.ai
venn-basic: Venn Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import time
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names (each set column's name is that set's label)
SET_A = "Pottery"  # role: set_a
SET_B = "Choir"  # role: set_b
SET_C = "Photography"  # role: set_c
SIZE = "People"  # role: size

# What the numbers count, for the line under the title: "<SIZE> in <n> <GROUPS>, <total> altogether"
GROUPS = "evening courses"

# Data: replace this block with your own table, for example df = pd.read_csv("sets.csv")
# One row per set and per overlap; the set columns flag which sets a row covers. Sizes are inclusive
# (the Pottery + Choir row counts the Pottery + Choir + Photography people too).
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [79, 111, 97, 36, 25, 27, 14],
    }
)

# Plot: reads only df and the constants above
names = [c for c in (SET_A, SET_B, SET_C) if c in df.columns]  # two or three sets
k = len(names)
regions = [frozenset(c) for r in range(1, k + 1) for c in combinations(range(k), r)]
flags = df[names].fillna(False).astype(bool).to_numpy()
sizes = np.nan_to_num(df[SIZE].to_numpy(dtype=float))
inclusive = {frozenset(np.flatnonzero(f).tolist()): v for f, v in zip(flags, sizes, strict=True)}

# Exclusive size of every region: inclusion-exclusion over the supersets of its member sets
exclusive = {s: sum((-1) ** (len(t) - len(s)) * inclusive.get(t, 0) for t in regions if s <= t) for s in regions}
total = sum(exclusive.values())
unit = SIZE.lower()

# Circle areas follow the set sizes; the distance of each pair follows its overlap area
radii = [np.sqrt(inclusive.get(frozenset([i]), 1.0) / np.pi) for i in range(k)]


def lens_area(r1, r2, d):
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return np.pi * min(r1, r2) ** 2
    a1 = r1**2 * np.arccos((d**2 + r1**2 - r2**2) / (2 * d * r1))
    a2 = r2**2 * np.arccos((d**2 + r2**2 - r1**2) / (2 * d * r2))
    return a1 + a2 - 0.5 * np.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))


def pair_distance(i, j):
    target = inclusive.get(frozenset([i, j]), 0)
    lo, hi = abs(radii[i] - radii[j]), radii[i] + radii[j]
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if lens_area(radii[i], radii[j], mid) > target else (lo, mid)
    return (lo + hi) / 2


centers = [np.array([0.0, 0.0])]
if k > 1:
    centers.append(np.array([pair_distance(0, 1), 0.0]))
if k > 2:
    d01, d02, d12 = pair_distance(0, 1), pair_distance(0, 2), pair_distance(1, 2)
    cx = (d02**2 - d12**2 + d01**2) / (2 * d01)
    cy = np.sqrt(max(d02**2 - cx**2, 0.0))
    centers.append(np.array([cx, cy]))
centers = np.array(centers)
radii = np.array(radii)

# Canvas: the circles span 85 % of the canvas along their longer side, one data scale on both axes
CANVAS = 2400
BORDER_TOP, BORDER_SIDE, BORDER_BOTTOM = 200, 60, 60
INNER_W, INNER_H = CANVAS - 2 * BORDER_SIDE, CANVAS - BORDER_TOP - BORDER_BOTTOM
box_lo, box_hi = (centers - radii[:, None]).min(axis=0), (centers + radii[:, None]).max(axis=0)
px = 0.85 * CANVAS / (box_hi - box_lo).max()  # pixels per data unit
mid = (box_lo + box_hi) / 2
x_lo, x_hi = mid[0] - INNER_W / 2 / px, mid[0] + INNER_W / 2 / px
y_lo, y_hi = mid[1] - INNER_H / 2 / px, mid[1] + INNER_H / 2 / px

# Region label anchors and hover cells: a grid over the plot area, each cell tagged with its region
gx, gy = np.meshgrid(np.linspace(x_lo, x_hi, 1000), np.linspace(y_lo, y_hi, 1000 * INNER_H // INNER_W))
dist = np.stack([np.hypot(gx - c[0], gy - c[1]) for c in centers])
inside = dist < radii[:, None, None]
edge_gap = np.abs(dist - radii[:, None, None]).min(axis=0)
anchors = {}
for s in regions:
    member = np.array([i in s for i in range(k)])
    mask = (inside == member[:, None, None]).all(axis=0)
    if mask.any():
        idx = np.argmax(np.where(mask, edge_gap, -1.0))
        anchors[s] = (gx.flat[idx], gy.flat[idx])

# Hover cells: a coarse grid of the covered area, with the region's words and count for the tooltip
CELL = 12  # pixels
hx, hy = np.meshgrid(np.arange(x_lo + CELL / 2 / px, x_hi, CELL / px), np.arange(y_lo + CELL / 2 / px, y_hi, CELL / px))
hdist = np.stack([np.hypot(hx - c[0], hy - c[1]) for c in centers])
hin = hdist < radii[:, None, None]
cells = {"x": [], "y": [], "region": [], "people": []}
for s in regions:
    member = np.array([i in s for i in range(k)])
    mask = (hin == member[:, None, None]).all(axis=0)
    members = [names[i] for i in sorted(s)]
    words = f"{members[0]} only" if len(s) == 1 else f"{' and '.join(members)} only" if len(s) < k else "All three"
    cells["x"] += hx[mask].tolist()
    cells["y"] += hy[mask].tolist()
    cells["region"] += [words] * int(mask.sum())
    cells["people"] += [f"{exclusive[s]:g} {unit}"] * int(mask.sum())

# Set names stand in the free corners of the plot area, each in the corner closest to its own circle
PAD = 40  # pixels from the frame
corners = [(x_lo, y_hi), (x_hi, y_hi), (x_lo, y_lo), (x_hi, y_lo)]  # top left, top right, bottom left, bottom right
LABEL_W, LABEL_H = 340, 110  # pixels, the name with its total below


def corner_cost(i, corner):
    cx_, cy_ = corner
    left, right = (
        (cx_ - PAD / px, cx_ - PAD / px - LABEL_W / px)
        if cx_ > mid[0]
        else (cx_ + PAD / px, cx_ + PAD / px + LABEL_W / px)
    )
    top, bottom = (
        (cy_ - PAD / px, cy_ - PAD / px - LABEL_H / px)
        if cy_ > mid[1]
        else (cy_ + PAD / px, cy_ + PAD / px + LABEL_H / px)
    )
    nearest = np.array(
        [
            np.clip(centers[:, 0], min(left, right), max(left, right)),
            np.clip(centers[:, 1], min(top, bottom), max(top, bottom)),
        ]
    ).T
    clearance = np.hypot(*(nearest - centers).T) - radii  # negative: the label block touches that circle
    penalty = 1e3 * max(0.0, -clearance.min() + 0.2)
    return penalty + np.hypot(cx_ - centers[i, 0], cy_ - centers[i, 1]) - radii[i]


best = min(permutations(range(len(corners)), k), key=lambda a: sum(corner_cost(i, corners[c]) for i, c in enumerate(a)))

# Figure
p = figure(
    width=CANVAS,
    height=CANVAS,
    title="venn-basic · python · bokeh · anyplot.ai",
    x_range=(x_lo, x_hi),
    y_range=(y_lo, y_hi),
    toolbar_location=None,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
    min_border_left=BORDER_SIDE,
    min_border_right=BORDER_SIDE,
)
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.add_layout(
    Title(
        text=f"{SIZE} in {['', 'one', 'two', 'three'][k]} {GROUPS}, {total:g} altogether",
        align="center",
        text_font_size="32pt",
        text_font_style="normal",
        text_color=INK_SOFT,
    ),
    "above",
)

circles = ColumnDataSource(
    {"x": centers[:, 0], "y": centers[:, 1], "r": radii, "color": [IMPRINT_PALETTE[i] for i in range(k)]}
)
# Fills first, then every outline on top of all fills
p.circle(x="x", y="y", radius="r", source=circles, fill_color="color", fill_alpha=0.35, line_color=None)
p.circle(x="x", y="y", radius="r", source=circles, fill_alpha=0, line_color="color", line_alpha=1.0, line_width=9)

# Exclusive counts inside their regions
for s, (rx, ry) in anchors.items():
    p.add_layout(
        Label(
            x=rx,
            y=ry,
            text=f"{exclusive[s]:g}",
            text_font_size="40pt",
            text_font_style="bold",
            text_align="center",
            text_baseline="middle",
            text_color=INK,
        )
    )

# Set names with their totals, in the free corners
for i, c in enumerate(best):
    cx_, cy_ = corners[c]
    on_right, on_top = cx_ > mid[0], cy_ > mid[1]
    ax = cx_ - PAD / px if on_right else cx_ + PAD / px
    ay = cy_ - PAD / px if on_top else cy_ + PAD / px
    name_y, total_y = (ay - 28 / px, ay - 88 / px) if on_top else (ay + 82 / px, ay + 24 / px)
    for text, y, size, style, color in (
        (names[i], name_y, "36pt", "bold", INK),
        (f"{inclusive.get(frozenset([i]), 0):g} {unit}", total_y, "28pt", "normal", INK_SOFT),
    ):
        p.add_layout(
            Label(
                x=ax,
                y=y,
                text=text,
                text_font_size=size,
                text_font_style=style,
                text_align="right" if on_right else "left",
                text_baseline="middle",
                text_color=color,
            )
        )

# Hover: an invisible grid of cells over the circles; the tooltip names the region and its count
hover_cells = p.rect(
    x="x", y="y", width=CELL / px, height=CELL / px, source=ColumnDataSource(cells), fill_alpha=0, line_alpha=0
)
p.add_tools(HoverTool(renderers=[hover_cells], tooltips="<div style='font-size: 28pt'><b>@region</b><br>@people</div>"))

# Style
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
W, H = CANVAS, CANVAS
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
