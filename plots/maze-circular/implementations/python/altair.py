""" anyplot.ai
maze-circular: Circular Maze Puzzle
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os
import sys


# Remove this file's directory from sys.path to avoid circular import with the altair package
if sys.path and os.path.exists(os.path.join(sys.path[0] or ".", "altair.py")):
    sys.path = sys.path[1:]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
WALL_COLOR = "#1A1A17" if THEME == "light" else "#E0DFD8"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ENTRY_COLOR = IMPRINT_PALETTE[2]  # Imprint blue, identical in both themes
GOAL_COLOR = IMPRINT_PALETTE[4]  # Imprint red, identical in both themes

# Columns: one row per wall vertex; walls are polylines grouped by WALL_ID
X = "x"  # role: extra
Y = "y"  # role: extra
WALL_ID = "wall"  # role: extra
STEP = "step"  # role: extra
STROKE = "stroke"  # role: extra

# Data: replace this block with your own table of wall polylines (x, y, wall, step, stroke)
rings = 7
difficulty = "medium"  # "easy", "medium" or "hard"
rng = np.random.default_rng(42)

# Sectors per ring: each ring holds a whole multiple of the previous ring's sectors,
# so every wall segment of a ring boundary belongs to exactly one outer cell.
base = {"easy": [8, 8, 16, 16, 16, 32, 32, 32, 32, 32], "medium": [12, 12, 24, 24, 24, 48, 48, 48, 48, 48]}
sectors = base.get(difficulty, [16, 16, 32, 32, 32, 64, 64, 64, 64, 64])[:rings]
radius_in = 1.0  # the goal disc has this radius; ring r spans radius_in + r .. radius_in + r + 1
outer_r = radius_in + rings
offset = -np.pi / sectors[-1]  # puts one outer sector centred at the top, for the entry

# Cells are (ring, sector); edges are openings that may be removed: sideways between
# neighbours in a ring, and between a cell and the inner cell below it.
edges = []
for r in range(rings):
    n = sectors[r]
    for s in range(n):
        edges.append(("side", r, s))
    if r > 0:
        k = sectors[r] // sectors[r - 1]
        for s in range(n):
            edges.append(("down", r, s))
rng.shuffle(edges)

parent = {(r, s): (r, s) for r in range(rings) for s in range(sectors[r])}
opened = set()
for kind, r, s in edges:
    a = (r, s)
    b = (r, (s + 1) % sectors[r]) if kind == "side" else (r - 1, s // (sectors[r] // sectors[r - 1]))
    ra, rb = a, b
    while parent[ra] != ra:
        ra = parent[ra]
    while parent[rb] != rb:
        rb = parent[rb]
    if ra != rb:
        parent[ra] = rb
        opened.add((kind, r, s))
# The goal disc joins the maze through exactly one opening in the innermost wall circle
goal_opening = int(rng.integers(sectors[0]))

records = []
wall_no = 0
arc_points = 8  # vertices per drawn arc segment
# Outer boundary: one polyline from the end of the entry sector round to its start
entry = sectors[-1] // 4
a0 = offset + 2 * np.pi * (entry + 1) / sectors[-1]
a1 = offset + 2 * np.pi * (entry + sectors[-1]) / sectors[-1]
th = np.linspace(a0, a1, 400)
for i, t in enumerate(th):
    records.append((outer_r * np.cos(t), outer_r * np.sin(t), f"w{wall_no}", i, 4.5))
wall_no += 1

# Ring boundaries: the inner circle of ring r is cut into the sectors of ring r
for r in range(rings):
    n = sectors[r]
    radius = radius_in + r
    for s in range(n):
        if r == 0:
            is_open = s == goal_opening
        else:
            is_open = ("down", r, s) in opened
        if not is_open:
            th = np.linspace(offset + 2 * np.pi * s / n, offset + 2 * np.pi * (s + 1) / n, arc_points)
            for i, t in enumerate(th):
                records.append((radius * np.cos(t), radius * np.sin(t), f"w{wall_no}", i, 3.0))
            wall_no += 1
    # Radial walls between sector s and s+1 of this ring
    for s in range(n):
        if ("side", r, s) not in opened:
            t = offset + 2 * np.pi * (s + 1) / n
            for i, rad in enumerate((radius, radius + 1.0)):
                records.append((rad * np.cos(t), rad * np.sin(t), f"w{wall_no}", i, 3.0))
            wall_no += 1

df = pd.DataFrame(records, columns=[X, Y, WALL_ID, STEP, STROKE])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
radius_max = float(np.hypot(df[X], df[Y]).max())
extent = radius_max * 1.25
VIEW_RATIO = 0.965  # the title takes height from the fitted view; a shorter y domain keeps the rings round

# The entry is the gap of the outer polyline: bisect its two end points
outer = df[df[STROKE] == df[STROKE].max()]
ends = outer.sort_values(STEP).iloc[[0, -1]]
entry_angle = np.arctan2(ends[Y].sum(), ends[X].sum())
markers = pd.DataFrame(
    {
        X: [0.0, (radius_max + 0.35) * np.cos(entry_angle), (radius_max + 1.05) * np.cos(entry_angle)],
        Y: [0.0, (radius_max + 0.35) * np.sin(entry_angle), (radius_max + 1.05) * np.sin(entry_angle)],
        "label": ["★", "▼", "START"],
    }
)

scale = alt.Scale(domain=[-extent, extent])
scale_y = alt.Scale(domain=[-extent * VIEW_RATIO, extent * VIEW_RATIO])


layers = [
    alt.Chart(df)
    .mark_line(color=WALL_COLOR, strokeCap="round", strokeJoin="round")
    .encode(
        x=alt.X(X.translate(ESCAPE), type="quantitative", axis=None, scale=scale),
        y=alt.Y(Y.translate(ESCAPE), type="quantitative", axis=None, scale=scale_y),
        detail=alt.Detail(WALL_ID.translate(ESCAPE), type="nominal"),
        order=alt.Order(STEP.translate(ESCAPE), type="quantitative"),
        strokeWidth=alt.StrokeWidth(STROKE.translate(ESCAPE), type="quantitative", scale=None, legend=None),
    )
]
for row, size, color, weight in (
    (0, 26, GOAL_COLOR, "bold"),
    (1, 14, ENTRY_COLOR, "normal"),
    (2, 18, ENTRY_COLOR, "bold"),
):
    layers.append(
        alt.Chart(markers.iloc[[row]])
        .mark_text(fontSize=size, fontWeight=weight, color=color)
        .encode(
            x=alt.X(X.translate(ESCAPE), type="quantitative", axis=None, scale=scale),
            y=alt.Y(Y.translate(ESCAPE), type="quantitative", axis=None, scale=scale_y),
            text=alt.Text("label", type="nominal"),
        )
    )

chart = (
    alt.layer(*layers)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("maze-circular · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
