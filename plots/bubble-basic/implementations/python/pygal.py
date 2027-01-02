""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2027-01-02
"""

import os
import sys


# Remove the script's own directory from sys.path so `import pygal` resolves to the
# installed package rather than this file (which shares the package name).
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
_r, _g, _b = int(INK_MUTED[1:3], 16), int(INK_MUTED[3:5], 16), int(INK_MUTED[5:7], 16)
GRID = f"rgba({_r}, {_g}, {_b}, 0.35)"  # lighter, theme-adaptive gridlines (pygal defaults to a hardcoded black)

# Imprint palette: all eight positions; a basic bubble chart uses the first for every bubble
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
R_MAX = 60  # radius in px of the bubble with the largest vehicle number; area is proportional to the number from zero
REF_SIZES = [200, 400, 600]  # reference bubbles of the size key, in vehicles per 1,000 residents
REF_X, REF_Y = [68, 80, 92], 76  # their position in data coordinates, in the empty top right corner
X_RANGE, Y_RANGE = (0, 100), (7, 93)
PX_PER_X = 26  # approximate plot pixels per x unit, places each number beside its bubble
KEY_TITLE = "Vehicles per 1,000 residents"

# Columns: set these to your table's column names
COVERAGE = "Public Transit Coverage (%)"  # role: x
CONGESTION = "Traffic Congestion Index (0–100 scale)"  # role: y
VEHICLES = "Vehicle registrations (per 1,000 residents)"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("cities.csv")
rng = np.random.default_rng(42)
coverage = np.concatenate([rng.uniform(5, 45, 15), rng.uniform(45, 70, 20), rng.uniform(70, 95, 15)])
rng.shuffle(coverage)
congestion = np.clip(85 - coverage * 0.65 + rng.normal(0, 9, len(coverage)), 15, 95)
vehicles = np.clip(200 + congestion * 4 + rng.normal(0, 60, len(coverage)), 150, 700)
df = pd.DataFrame({COVERAGE: coverage.round(1), CONGESTION: congestion.round(1), VEHICLES: vehicles.round(0)})

# Plot: reads only df and the constants above
# Bubble area is proportional to the vehicle number counted from zero: r = R_MAX * sqrt(v / v_max)
v_max = df[VEHICLES].max()


def radius(v):
    return R_MAX * (v / v_max) ** 0.5


# Hover text of every bubble: coverage, congestion and vehicle number, looked up by its position
complete = df.dropna(subset=[COVERAGE, CONGESTION, VEHICLES])
hover = {(x, y): f"{x:.1f}% coverage, congestion {y:.1f}, {v:.0f} vehicles/1,000" for x, y, v in complete.to_numpy()}
hover_ref = {x: f"Reference: {n} vehicles per 1,000 residents" for x, n in zip(REF_X, REF_SIZES, strict=True)}

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[0] for _ in range(3)),
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    # `dot_opacity` (not `opacity`) governs the static fill alpha of XY dots:
    # pygal's `.dot` CSS rule cascades after `.reactive`.
    dot_opacity=0.55,
    opacity=0.70,
    opacity_hover=0.95,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_label_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
    value_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
    value_colors=(INK, INK, INK),
    tooltip_font_size=36,
    title_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
    label_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
    major_label_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
    legend_font_family="Helvetica Neue, Helvetica, Arial, sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="bubble-basic · python · pygal · anyplot.ai",
    x_title=COVERAGE,
    y_title=CONGESTION,
    show_legend=False,
    range=Y_RANGE,
    xrange=X_RANGE,
    y_labels=[20, 40, 60, 80],
    x_labels=list(range(10, 100, 10)),
    stroke=False,
    dots_size=20,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda x: f"{x:.0f}%",
    value_formatter=lambda x: f"{x:.0f}",
    margin_top=80,
    margin_bottom=80,
    margin_left=100,
    margin_right=80,
    tooltip_border_radius=8,
    tooltip_fancy_mode=True,
    print_values=False,
    print_labels=True,
    spacing=30,
)

# Thin page-colored outline around every bubble keeps overlapping dots individually
# traceable; graph.css's default `.dot` rule ties the stroke to the fill color, so it
# needs an `!important` override (inline css is not templated with the chart id).
chart.css = (
    "file://style.css",
    "file://graph.css",
    f"inline:.dot {{ stroke: {PAGE_BG} !important; stroke-width: 6px !important; stroke-opacity: 1 !important; }}",
)

# One series holds all bubbles; each point carries its own radius in "node"
points = [
    {"value": (float(x), float(y)), "node": {"r": float(radius(v))}}
    for x, y, v in zip(complete[COVERAGE], complete[CONGESTION], complete[VEHICLES], strict=True)
]
chart.add("Cities", points, formatter=lambda p: hover[(float(p[0]), float(p[1]))])

# Size key: reference bubbles drawn like the data, each with its number beside it, and the key title above
ref_points = [{"value": (x, REF_Y), "node": {"r": float(radius(n))}} for x, n in zip(REF_X, REF_SIZES, strict=True)]
chart.add("Size key", ref_points, formatter=lambda p: hover_ref[p[0]])

label_points = [
    {"value": (x + (radius(n) - 22) / PX_PER_X, REF_Y + 2.7), "label": str(n), "node": {"r": 1, "opacity": 0}}
    for x, n in zip(REF_X, REF_SIZES, strict=True)
]
label_points.append({"value": (66, 90), "label": KEY_TITLE, "node": {"r": 1, "opacity": 0}})
chart.add("Size key labels", label_points, formatter=lambda p: "")

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
