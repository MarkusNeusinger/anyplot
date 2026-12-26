"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
import os
import re
import textwrap
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.spatial.distance import pdist


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint diverging ramp for filled cells: the midpoint is the page color
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]
N_BUCKETS = 40  # cells share one pygal series per color step of the ramp
TEXT_PX = 40
SANS = "DejaVu Sans, Arial, sans-serif"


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


# Columns: set these to your table's labels
ACTIVITY = "Leisure activity"  # role: y
OCCUPATION = "Occupation"  # role: x
DIFFERENCE = "Difference from the average share (percentage points)"  # role: value

# Data: replace this block with your own long table, one row per activity and occupation pair
rng = np.random.default_rng(42)
occupation_groups = {
    "outdoor": ["Farmers", "Miners", "Drivers", "Pilots"],
    "office": ["Lawyers", "Bankers", "Clerks", "Judges"],
    "care": ["Nurses", "Medics", "Chefs", "Artists"],
}
activity_groups = {
    "nature": ["Fishing", "Hiking", "Camping", "Gardening", "Sailing"],
    "mind": ["Chess", "Reading", "Golf", "Painting", "Gaming"],
    "body": ["Yoga", "Running", "Cycling", "Dancing", "Cooking", "Knitting"],
}
# Typical difference in percentage points for each pair of groups
typical = {
    ("nature", "outdoor"): 15,
    ("nature", "office"): -9,
    ("nature", "care"): -4,
    ("mind", "outdoor"): -11,
    ("mind", "office"): 14,
    ("mind", "care"): 2,
    ("body", "outdoor"): -3,
    ("body", "office"): -6,
    ("body", "care"): 13,
}
records = [
    (activity, occupation, typical[a_group, o_group] + rng.normal(0, 4.5))
    for a_group, activities in activity_groups.items()
    for o_group, occupations in occupation_groups.items()
    for activity in activities
    for occupation in occupations
]
df = pd.DataFrame(records, columns=[ACTIVITY, OCCUPATION, DIFFERENCE]).round({DIFFERENCE: 1})

# Plot: reads only df and the constants above
table = df.pivot_table(index=ACTIVITY, columns=OCCUPATION, values=DIFFERENCE, sort=False)
filled = table.apply(lambda col: col.fillna(col.mean())).fillna(0.0)  # imputed for the clustering order only
row_dend = dendrogram(linkage(pdist(filled.to_numpy()), method="ward"), no_plot=True)
col_dend = dendrogram(linkage(pdist(filled.to_numpy().T), method="ward"), no_plot=True)
table = table.iloc[row_dend["leaves"], col_dend["leaves"]]
n_rows, n_cols = table.shape

# Color scale: symmetric around zero, with round tick values
peak = float(np.nanmax(np.abs(table.to_numpy())))
tick_step = 10 ** math.floor(math.log10(peak))
limit = math.ceil(peak / (tick_step / 2)) * (tick_step / 2)
ticks = np.arange(-math.floor(limit / tick_step), math.floor(limit / tick_step) + 1) * tick_step

# Layout in canvas pixels: row tree left, column tree above, names right and below, color bar at the far right
title = "heatmap-clustered · python · pygal · anyplot.ai"
LEFT_PX, TOP_PX, BOTTOM_PX = 250, 190, 90
NAMES_PX = 24 + 0.62 * TEXT_PX * max(len(str(name)) for name in table.index)
BAR_X_PX, BAR_W_PX = NAMES_PX + 60, 52
RIGHT_PX = BAR_X_PX + 440
style_options = {
    "background": PAGE_BG,
    "plot_background": PAGE_BG,
    "foreground": INK,
    "foreground_strong": INK,
    "foreground_subtle": INK_MUTED,
    "guide_stroke_color": PAGE_BG,
    "major_guide_stroke_color": PAGE_BG,
    "font_family": SANS,
    "title_font_family": SANS,
    "label_font_family": SANS,
    "major_label_font_family": SANS,
    "legend_font_family": SANS,
    "value_font_family": SANS,
    "value_label_font_family": SANS,
    "tooltip_font_family": SANS,
    "title_font_size": 66,
    "label_font_size": 48,
    "major_label_font_size": 48,
    "legend_font_size": TEXT_PX,
    "value_font_size": TEXT_PX,
    "value_label_font_size": TEXT_PX,
    "tooltip_font_size": TEXT_PX,
    "opacity": "1",
    "stroke_opacity": "1",
    "dot_opacity": "1",
}
options = {
    "width": 3200,
    "height": 1800,
    "title": title,
    "x_title": OCCUPATION,
    "y_title": ACTIVITY,
    "show_legend": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "show_x_guides": False,
    "show_y_guides": False,
    "print_labels": True,
    "margin": 40,
    "spacing": 40,
}
probe = pygal.XY(**options, style=Style(**style_options))  # one render tells how many pixels the plot area gets
probe.add("", [(0, 0), (1, 1)])
plot_w, plot_h = map(
    float, re.search(r'class="plot".*?width="([\d.]+)" height="([\d.]+)"', probe.render().decode()).groups()
)
cw = (plot_w - LEFT_PX - RIGHT_PX) / n_cols  # cell width in pixels
ch = (plot_h - TOP_PX - BOTTOM_PX) / n_rows  # cell height in pixels
SHORT_PX = min(cw, ch)  # a cell is a line as thick as its short side, running along its long side
GAP = min(3.0, SHORT_PX * 0.1)
DOT_R = max((SHORT_PX - GAP) / 2, 0.5)
# pygal widens every range by 2 % on each side, so ask for a range that is 1.04 times narrower than the plot area
x_lo, x_hi = -LEFT_PX / cw, n_cols + RIGHT_PX / cw
y_lo, y_hi = -BOTTOM_PX / ch, n_rows + TOP_PX / ch
PAD = 0.02 / 1.04

# Cells: one thick line per cell, grouped by color step. The line ends sit half a thickness inside the cell, where
# the square caps finish it and where the round hover dots, which carry the tooltip text, stay inside the cell.
wide = cw >= ch
steps = {}
for i, activity in enumerate(table.index):
    y = n_rows - i - 0.5
    for j, occupation in enumerate(table.columns):
        value = table.iat[i, j]
        step = -1 if math.isnan(value) else min(int((value + limit) / (2 * limit) * N_BUCKETS), N_BUCKETS - 1)
        text = f"{activity} · {occupation}: " + ("no data" if step < 0 else f"{value:+.1f} points")
        hover = lambda _, text=text: text  # noqa: E731
        half_x, half_y = (0.5 - SHORT_PX / 2 / cw, 0) if wide else (0, 0.5 - SHORT_PX / 2 / ch)
        steps.setdefault(step, []).extend(
            [
                {"value": (j + 0.5 - half_x, y - half_y), "formatter": hover},
                {"value": (j + 0.5 + half_x, y + half_y), "formatter": hover},
                (None, None),
            ]
        )
cells = [
    (
        "No data"
        if step < 0
        else f"{(step / N_BUCKETS * 2 - 1) * limit:+.0f} to {((step + 1) / N_BUCKETS * 2 - 1) * limit:+.0f}",
        points[:-1],
        INK_MUTED if step < 0 else ramp_color(DIV_FIELDS, (step + 0.5) / N_BUCKETS),
    )
    for step, points in sorted(steps.items())
]

# Color bar: thin stacked segments, high values at the top
bar_h = 0.7 * n_rows  # in rows
bar_top = n_rows / 2 + bar_h / 2
bar_x0 = n_cols + BAR_X_PX / cw
bar_x1 = bar_x0 + BAR_W_PX / cw
n_seg = 60
bar = [(bar_top - (k + 0.5) * bar_h / n_seg, ramp_color(DIV_FIELDS, 1 - (k + 0.5) / n_seg)) for k in range(n_seg)]

# Dendrograms: one series each, the links separated by None; leaves touch the matrix
trees = []
for dend, is_row in ((row_dend, True), (col_dend, False)):
    top = max(max(d) for d in dend["dcoord"])
    path = []
    for ic, dc in zip(dend["icoord"], dend["dcoord"], strict=True):
        for pos, depth in zip(ic, dc, strict=True):
            pos, depth = (pos - 5) / 10 + 0.5, depth / top
            path.append(
                (-depth * (LEFT_PX - 30) / cw, n_rows - pos) if is_row else (pos, n_rows + depth * (TOP_PX - 20) / ch)
            )
        path.append((None, None))
    trees.append(path[:-1])

# Text: pygal prints a point's label 1 text height right of it and 1.33 text heights below it, so shift the points
SHIFT_X, SHIFT_Y = TEXT_PX, TEXT_PX * 4 / 3 - 14  # baseline 14 px under the point it names
title_lines = textwrap.wrap(DIFFERENCE, 22)
texts = [
    (
        False,
        [(n_cols + (24 - SHIFT_X) / cw, n_rows - i - 0.5 + SHIFT_Y / ch, str(s)) for i, s in enumerate(table.index)],
    ),
    (True, [(j + 0.5 - SHIFT_X / cw, -(54 - TEXT_PX * 4 / 3) / ch, str(s)) for j, s in enumerate(table.columns)]),
    (
        False,
        [
            (bar_x1 + (14 - SHIFT_X) / cw, bar_top - (limit - t) / (2 * limit) * bar_h + SHIFT_Y / ch, f"{t:g}")
            for t in ticks
        ],
    ),
    (
        False,
        [
            (bar_x0 - SHIFT_X / cw, bar_top + (40 + 50 * (len(title_lines) - 1 - k) + SHIFT_Y) / ch, line)
            for k, line in enumerate(title_lines)
        ],
    ),
]
if table.isna().to_numpy().any():
    texts.append((False, [(bar_x0 - SHIFT_X / cw, bar_top - bar_h - (90 - SHIFT_Y) / ch, "Grey cell: no data")]))

# Series order: cells, color bar, trees, texts. pygal's .reactive rule fixes every path at one width, so each group
# gets its own rule; the text series are colored like the page so that pygal picks a readable ink for them.
n_cells, n_bar, n_trees = len(cells), len(bar), len(trees)
colors = [color for _, _, color in cells] + [color for _, color in bar] + [INK_SOFT] * n_trees + [PAGE_BG] * len(texts)
cell_paths = ", ".join(f".serie-{k} path.line.reactive" for k in range(n_cells))
bar_paths = ", ".join(f".serie-{k} path.line.reactive" for k in range(n_cells, n_cells + n_bar))
tree_paths = ", ".join(f".serie-{k} path.line.reactive" for k in range(n_cells + n_bar, n_cells + n_bar + n_trees))
start_texts = ", ".join(
    f".serie-{n_cells + n_bar + n_trees + k} text.label" for k, (centered, _) in enumerate(texts) if not centered
)
middle_texts = ", ".join(
    f".serie-{n_cells + n_bar + n_trees + k} text.label" for k, (centered, _) in enumerate(texts) if centered
)
css = [
    "file://style.css",
    "file://graph.css",
    "inline:.tooltip .legend, .tooltip .label, .tooltip .value, .tooltip .x_label { font-size: 1em; }",
    "inline:.axis path, .axis line { stroke: none; }",
    f"inline:{cell_paths} {{ stroke-width: {SHORT_PX - GAP:.2f} !important; }}",
    f"inline:{bar_paths} {{ stroke-width: {bar_h * ch / n_seg + 1:.2f} !important; }}",
    f"inline:{tree_paths} {{ stroke-width: 4 !important; }}",
    f"inline:{start_texts} {{ text-anchor: start; }}",
    f"inline:{middle_texts} {{ text-anchor: middle; }}",
]
chart = pygal.XY(
    **options,
    xrange=(x_lo + PAD * (x_hi - x_lo), x_hi - PAD * (x_hi - x_lo)),
    range=(y_lo + PAD * (y_hi - y_lo), y_hi - PAD * (y_hi - y_lo)),
    css=css,
    style=Style(**style_options, colors=tuple(colors)),
)
for name, points, _ in cells:
    chart.add(
        name,
        points,
        allow_interruptions=True,
        stroke_style={"width": SHORT_PX - GAP, "linecap": "square"},
        dots_size=DOT_R,
    )
for k, (y, _) in enumerate(bar):
    chart.add(
        f"bar {k}",
        [(bar_x0, y), (bar_x1, y)],
        show_dots=False,
        stroke_style={"width": bar_h * ch / n_seg + 1, "linecap": "butt"},
    )
for name, path in zip(("row tree", "column tree"), trees, strict=True):
    chart.add(name, path, show_dots=False, allow_interruptions=True, stroke_style={"width": 4})
for k, (_, points) in enumerate(texts):
    chart.add(f"text {k}", [{"value": (x, y), "label": s} for x, y, s in points], stroke=False, dots_size=0)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
