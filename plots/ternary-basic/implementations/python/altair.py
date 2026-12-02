""" anyplot.ai
ternary-basic: Basic Ternary Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os
import sys

import numpy as np
import pandas as pd
from PIL import Image


# Clean sys.path early to avoid importing this file as 'altair' (file naming conflict)
_script_dir = os.path.dirname(os.path.abspath(__file__))
while _script_dir in sys.path:
    sys.path.remove(_script_dir)

import altair as alt  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_STEP = 20  # grid lines and edge ticks every 20 % of each component
TICK_LENGTH = 0.03  # edge tick length in triangle units (side length = 1)

# Columns: set these to your table's column names
SAND = "Sand (%)"  # role: component_a
SILT = "Silt (%)"  # role: component_b
CLAY = "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
np.random.seed(42)
n_points = 50
composition = np.random.dirichlet([2, 2, 2], size=n_points) * 100
df = pd.DataFrame({SAND: composition[:, 0], SILT: composition[:, 1], CLAY: composition[:, 2]})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
parts = [SAND, SILT, CLAY]
labels = [c.split(" (")[0] for c in parts]

# Ternary to Cartesian: bottom-left vertex = 100 % of the first component,
# bottom-right = 100 % of the second, top = 100 % of the third
height = np.sqrt(3) / 2


def to_xy(a, b, c):
    total = a + b + c
    return b / total + 0.5 * c / total, c / total * height


px, py = to_xy(df[SAND], df[SILT], df[CLAY])
points_df = df.assign(x=px, y=py)

triangle_df = pd.DataFrame({"x": [0, 1, 0.5, 0], "y": [0, 0, height, 0], "order": [0, 1, 2, 3]})

# Grid lines: each set keeps one component constant, parallel to the side opposite its vertex
steps = np.arange(GRID_STEP, 100, GRID_STEP)
grid_rows = []
for pct in steps:
    for ends in (
        ((100 - pct, 0, pct), (0, 100 - pct, pct)),  # constant third component
        ((100 - pct, pct, 0), (0, pct, 100 - pct)),  # constant second component
        ((pct, 100 - pct, 0), (pct, 0, 100 - pct)),  # constant first component
    ):
        (x1, y1), (x2, y2) = to_xy(*ends[0]), to_xy(*ends[1])
        grid_rows.append({"x": x1, "y": y1, "x2": x2, "y2": y2})
grid_df = pd.DataFrame(grid_rows)

# Edge ticks: bottom edge reads the first component (100 % at the left vertex),
# left edge the third (rising to the top), right edge the second (rising toward the bottom-right vertex)
tick_rows = []
for pct in steps:
    tx = pct / 100
    tick_rows.append(
        {"x": tx, "y": 0, "x2": tx, "y2": -TICK_LENGTH, "label": str(100 - pct), "label_x": tx, "label_y": -0.06}
    )
    cx, cy = 0.5 * pct / 100, pct / 100 * height
    dx, dy = -TICK_LENGTH * np.cos(np.pi / 6), -TICK_LENGTH * np.sin(np.pi / 6)
    tick_rows.append(
        {
            "x": cx,
            "y": cy,
            "x2": cx + dx,
            "y2": cy + dy,
            "label": str(pct),
            "label_x": cx + dx * 2.5,
            "label_y": cy + dy * 2.5,
        }
    )
    sx, sy = 1 - 0.5 * pct / 100, pct / 100 * height
    dx = TICK_LENGTH * np.cos(np.pi / 6)
    tick_rows.append(
        {
            "x": sx,
            "y": sy,
            "x2": sx + dx,
            "y2": sy + dy,
            "label": str(100 - pct),
            "label_x": sx + dx * 2.5,
            "label_y": sy + dy * 2.5,
        }
    )
tick_df = pd.DataFrame(tick_rows)

vertex_df = pd.DataFrame(
    {"x": [0, 1, 0.5], "y": [-0.12, -0.12, height + 0.08], "label": [f"{name} (100%)" for name in labels]}
)

# Shared scales keep one unit equally long on both axes, so the triangle stays equilateral
x_scale = alt.Scale(domain=[-0.1, 1.1], nice=False)
y_scale = alt.Scale(domain=[-0.15, 1.0], nice=False)
x_enc = alt.X("x:Q", scale=x_scale)
y_enc = alt.Y("y:Q", scale=y_scale)

triangle = alt.Chart(triangle_df).mark_line(strokeWidth=1.5, color=INK_SOFT).encode(x=x_enc, y=y_enc, order="order:O")
grid = (
    alt.Chart(grid_df)
    .mark_rule(strokeWidth=0.5, opacity=0.15, color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
)
ticks = alt.Chart(tick_df).mark_rule(strokeWidth=0.75, color=INK_SOFT).encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
tick_labels = (
    alt.Chart(tick_df)
    .mark_text(fontSize=10, color=INK_SOFT)
    .encode(x=alt.X("label_x:Q", scale=x_scale), y=alt.Y("label_y:Q", scale=y_scale), text="label:N")
)
vertex_text = (
    alt.Chart(vertex_df).mark_text(fontSize=13, fontWeight="bold", color=INK).encode(x=x_enc, y=y_enc, text="label:N")
)
points = (
    alt.Chart(points_df)
    .mark_point(filled=True, size=130, opacity=0.8, color=IMPRINT_PALETTE[0])
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[alt.Tooltip(c.translate(ESCAPE), type="quantitative", title=c, format=".1f") for c in parts],
    )
)

chart = (
    alt.layer(grid, triangle, ticks, tick_labels, vertex_text, points)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="ternary-basic · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_axis(grid=False, domain=False, ticks=False, labels=False, title=None)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Output
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Equal unit lengths need a fixed view, so the PNG lands a little short of the
# square canvas: centre it on PAGE_BG (never crop).
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
