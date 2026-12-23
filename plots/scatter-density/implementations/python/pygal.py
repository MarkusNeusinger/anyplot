""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Created: 2026-12-23
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.spatial import cKDTree


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks: points colored by density sit on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
RADIUS_SD = 0.1  # neighbour radius, in standard deviations of each axis
DENSITY_CLASSES = 6  # steps of the colour key, from sparse to dense

# Columns: set these to your table's column names
MEASURED = "Measured 28-day strength (MPa)"  # role: x
PREDICTED = "Predicted 28-day strength (MPa)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("cylinder_tests.csv")
np.random.seed(42)
n_core, n_fringe = 3000, 200
measured_core = np.random.gamma(shape=22, scale=1.75, size=n_core)
predicted_core = 1.5 + 0.96 * measured_core + np.random.normal(0, 2.2, n_core)
measured_fringe = np.random.uniform(22, 68, n_fringe)
predicted_fringe = measured_fringe + np.random.normal(0, 7, n_fringe)
df = pd.DataFrame(
    {
        MEASURED: np.round(np.concatenate([measured_core, measured_fringe]), 1),
        PREDICTED: np.round(np.concatenate([predicted_core, predicted_fringe]), 1),
    }
)

# Plot: density from the positions, both axes scaled by their spread before distances are measured
points = df[[MEASURED, PREDICTED]].dropna().astype(float)
scaled = (points - points.mean()) / points.std()
tree = cKDTree(scaled.to_numpy())
points["neighbours"] = tree.query_ball_point(scaled.to_numpy(), r=RADIUS_SD, return_length=True) - 1
points = points.sort_values("neighbours", kind="stable")

top_count = max(int(points["neighbours"].max()), DENSITY_CLASSES)
edges = np.unique(np.round(np.linspace(0, top_count + 1, DENSITY_CLASSES + 1)).astype(int))
points["density_class"] = np.searchsorted(edges, points["neighbours"], side="right") - 1
n_classes = len(edges) - 1
class_colors = [ramp_color(SEQ_MARKS, i / max(n_classes - 1, 1)) for i in range(n_classes)]

# One shared scale for both axes, since both hold the same quantity
lo = min(points[MEASURED].min(), points[PREDICTED].min())
hi = max(points[MEASURED].max(), points[PREDICTED].max())
pad = 0.03 * (hi - lo)
axis_range = (math.floor(lo - pad), math.ceil(hi + pad))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*class_colors, INK),
    value_colors=(INK,) * (n_classes + 1),
    opacity="1",
    opacity_hover="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=44,
    tooltip_font_size=36,
    stroke_width=4,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="scatter-density · python · pygal · anyplot.ai",
    x_title=MEASURED,
    y_title=PREDICTED,
    stroke=False,
    dots_size=5,
    range=axis_range,
    xrange=axis_range,
    show_x_guides=True,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=40,
    truncate_legend=-1,
    margin_top=40,
    margin_left=40,
    margin_right=455,
    margin_bottom=150,
    spacing=36,
    print_labels=True,
    x_value_formatter=lambda v: f"{v:g}",
    value_formatter=lambda v: f"{v:g}",
)

# Sparse classes first, so the densest points are drawn on top
for i in range(n_classes):
    members = points[points["density_class"] == i]
    class_range = f"{edges[i]}–{edges[i + 1] - 1}"
    chart.add(
        f"Neighbours within {RADIUS_SD:g} SD: {class_range}" if i == 0 else class_range,
        list(zip(members[MEASURED], members[PREDICTED], strict=True)),
    )

# The 1:1 line is labeled at its upper end instead of getting a square legend box
chart.add(
    None,
    [(axis_range[0], axis_range[0]), {"value": (axis_range[1], axis_range[1]), "label": "1:1 line"}],
    stroke=True,
    dots_size=0,
    stroke_style={"width": 5, "dasharray": "24, 14"},
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
