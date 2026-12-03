"""anyplot.ai
bubble-basic: Basic Bubble Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Created: 2026-12-03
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
N_TIERS = 7  # pygal has no per-point size, so bubbles are grouped into this many size tiers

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
# Quantile tiers keep every tier populated (pygal has one dot size per series, not per point).
size_max = df[VEHICLES].max()
bin_edges = np.nanquantile(df[VEHICLES], np.linspace(0, 1, N_TIERS + 1))
tier = np.clip(np.digitize(df[VEHICLES], bin_edges[1:-1]), 0, N_TIERS - 1)

# Bubble area is proportional to the value: radius = R_MAX * sqrt(value / max value).
R_MAX = 55
tier_radius = [round(R_MAX * (((bin_edges[t] + bin_edges[t + 1]) / 2) / size_max) ** 0.5) for t in range(N_TIERS)]
tier_labels = [f"{bin_edges[t]:.0f}–{bin_edges[t + 1]:.0f} vehicles/1,000" for t in range(N_TIERS)]

# Size legend: reference bubbles drawn like the data marks, in the empty top-right of the plot.
ref_values = np.round(np.linspace(df[VEHICLES].min(), size_max, 3), -1)
ref_radius = [round(R_MAX * (v / size_max) ** 0.5) for v in ref_values]
y_top = df[CONGESTION].max() * 1.3
ref_x = np.linspace(df[COVERAGE].quantile(0.45), df[COVERAGE].max() - 4, len(ref_values))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(IMPRINT_PALETTE[0] for _ in range(N_TIERS + len(ref_values))),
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
    value_font_size=36,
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
    x_title=f"{COVERAGE}  —  bubble area = vehicles per 1,000 residents",
    y_title=CONGESTION,
    show_legend=False,
    range=(0, y_top),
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
    print_labels=True,  # only the size-legend bubbles carry a label
    spacing=30,
)

# Thin page-colored outline around every bubble keeps overlapping dots individually
# traceable; graph.css's default `.dot` rule ties the stroke to the fill color, so it
# needs an `!important` override (inline css is not templated with the chart id).
chart.css = (
    "file://style.css",
    "file://graph.css",
    f"inline:text.label {{ font-size: 40px !important; fill: {INK} !important; stroke: none !important; text-anchor: middle !important; }}",
    f"inline:.dot {{ stroke: {PAGE_BG} !important; stroke-width: 6px !important; stroke-opacity: 1 !important; }}",
)

for t in range(N_TIERS):
    members = df[tier == t]
    points = [{"value": (float(x), float(y))} for x, y in zip(members[COVERAGE], members[CONGESTION], strict=True)]
    chart.add(tier_labels[t], points, dots_size=tier_radius[t])

for x, v, r in zip(ref_x, ref_values, ref_radius, strict=True):
    point = {"value": (float(x), float(y_top * 0.82)), "label": f"{v:.0f}"}
    chart.add(f"Size reference: {v:.0f}", [point], dots_size=r)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
