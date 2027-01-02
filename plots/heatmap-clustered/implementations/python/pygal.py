""" anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: pygal 3.1.3 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import math
import os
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

# Constants
# Imprint diverging ramp for filled cells: the midpoint is the page color
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]
N_STEPS = 48  # color steps of the cells and of the color bar
MISSING = INK_MUTED  # a cell without a value: never a color of the ramp
# Layout in cell units: the row tree, the color bar and the room above the matrix
TREE_W, BAR_GAP, BAR_W, BAR_ROOM, TREE_H = 1.6, 0.4, 0.45, 0.85, 3.2
GAP = (0.022, 0.05)  # page-colored gap around a cell, in cell units (x, y)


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


def cell(x, y, w=1.0, h=1.0, inset=(0.0, 0.0)):
    """A closed rectangle as five points, ending in None so one series holds many of them."""
    x0, x1, y0, y1 = x + inset[0], x + w - inset[0], y + inset[1], y + h - inset[1]
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0), None]


def cluster(matrix):
    """Ward leaf order of the rows of a matrix and its links as (leaf positions, heights from 0 to 1)."""
    if len(matrix) < 2:
        return list(range(len(matrix))), []
    tree = dendrogram(linkage(pdist(matrix), method="ward"), no_plot=True)
    top = max(max(heights) for heights in tree["dcoord"]) or 1.0
    links = [
        ([c / 10 for c in ic], [h / top for h in dc]) for ic, dc in zip(tree["icoord"], tree["dcoord"], strict=True)
    ]
    return tree["leaves"], links


# Columns: set these to your table's labels
ACTIVITY = "Leisure activity"  # role: y
OCCUPATION = "Occupation"  # role: x
SHARE_GAP = "Difference from the average share (percentage points)"  # role: value

# Data: replace this block with your own long table, for example df = pd.read_csv("leisure.csv")
np.random.seed(42)

activities = {
    "Fishing": 0,
    "Hunting": 0,
    "Camping": 0,
    "Gardening": 0,
    "Yoga": 1,
    "Reading": 1,
    "Knitting": 1,
    "Baking": 1,
    "Golf": 2,
    "Sailing": 2,
    "Opera": 2,
    "Skiing": 2,
    "Gaming": 3,
    "Drawing": 3,
    "Poetry": 3,
    "Chess": 3,
}
occupations = {
    "Farmers": 0,
    "Miners": 0,
    "Roofers": 0,
    "Nurses": 1,
    "Medics": 1,
    "Chefs": 1,
    "Lawyers": 2,
    "Bankers": 2,
    "Coders": 3,
    "Artists": 3,
}
# Mean difference of each activity group (rows) in each occupation group (columns), in percentage points
group_means = np.array([[17, -6, -9, -4], [-7, 14, -5, 6], [-10, -4, 16, -3], [-8, 2, -4, 15]], dtype=float)

rows = []
for activity, ag in activities.items():
    for occupation, og in occupations.items():
        value = np.clip(group_means[ag, og] + np.random.randn() * 4.5, -25, 25)
        rows.append((activity, occupation, round(float(value), 1)))
df = pd.DataFrame(rows, columns=[ACTIVITY, OCCUPATION, SHARE_GAP])

# Plot: reads only df and the constants above
table = df.pivot_table(index=ACTIVITY, columns=OCCUPATION, values=SHARE_GAP, sort=False)
filled = np.nan_to_num(table.to_numpy(dtype=float))  # missing cells count as average for the ordering only
row_order, row_links = cluster(filled)
col_order, col_links = cluster(filled.T)
table = table.iloc[row_order, col_order]
values = table.to_numpy(dtype=float)
n_rows, n_cols = values.shape
limit = float(np.nanmax(np.abs(values)))

# Color bar ticks at round values: the largest 1-2-5 step that gives at least four ticks
span = 2 * limit / 4
tick_step = max(
    s * 10 ** math.floor(math.log10(span)) for s in (1, 2, 5) if s * 10 ** math.floor(math.log10(span)) <= span
)
ticks = [k * tick_step for k in range(math.ceil(-limit / tick_step), math.floor(limit / tick_step) + 1)]

bar_x = n_cols + TREE_W + BAR_GAP
total_x = bar_x + BAR_W + BAR_ROOM
total_y = n_rows + TREE_H


def step_of(value):
    """Index of the color step that a value falls into."""
    return min(int((value + limit) / (2 * limit) * N_STEPS), N_STEPS - 1)


steps = [[] for _ in range(N_STEPS)]
missing, hover = [], []
for i in range(n_rows):
    y = n_rows - 1 - i
    for j in range(n_cols):
        value = values[i, j]
        if np.isnan(value):
            missing += cell(j, y, inset=GAP)
            text = f"{table.index[i]} · {table.columns[j]}: no data"
        else:
            steps[step_of(value)] += cell(j, y, inset=GAP)
            text = f"{table.index[i]} · {table.columns[j]}: {value:+.1f} points"
        hover += [
            {"value": (j + share, y + 0.5), "formatter": lambda _, t=text: t, "node": {"r": 36, "opacity": 0}}
            for share in (1 / 6, 1 / 2, 5 / 6)
        ]

# Both trees: leaves on the matrix edge, roots outward; None lifts the pen between links
links = []
for ic, heights in row_links:
    links += [(n_cols + TREE_W * h, n_rows - c) for c, h in zip(ic, heights, strict=True)] + [None]
for ic, heights in col_links:
    links += [(c, n_rows + TREE_H * h) for c, h in zip(ic, heights, strict=True)] + [None]

# Color bar: the same color steps stacked up the height of the matrix
for k in range(N_STEPS):
    steps[k] += cell(bar_x, k * n_rows / N_STEPS, BAR_W, n_rows / N_STEPS)

# Tick labels and the wrapped title sit on invisible dots that pygal prints labels for
tick_labels = [
    {"value": (bar_x + BAR_W + 0.08, n_rows * (t + limit) / (2 * limit)), "label": f"{t:g}", "node": {"r": 0}}
    for t in ticks
]
title_lines = textwrap.wrap(SHARE_GAP, 22)
title_labels = [
    {"value": (bar_x - 1.2, n_rows + 0.55 * (len(title_lines) - k) + 0.3), "label": line, "node": {"r": 0}}
    for k, line in enumerate(title_lines)
]

title = "heatmap-clustered · python · pygal · anyplot.ai"
colors = [ramp_color(DIV_FIELDS, (k + 0.5) / N_STEPS) for k in range(N_STEPS)] + [MISSING, INK_SOFT, INK, INK, INK]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=colors,
    title_font_size=48,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=40,
    value_font_size=40,
    stroke_width=1,
    opacity="1",
    stroke_opacity="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=OCCUPATION,
    y_title=ACTIVITY,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    margin=30,
    spacing=24,
    xrange=(0, total_x),
    range=(0, total_y),
    x_labels=[{"value": j + 0.5, "label": str(name)} for j, name in enumerate(table.columns)],
    y_labels=[{"value": n_rows - i - 0.5, "label": str(name)} for i, name in enumerate(table.index)],
    print_labels=True,
    allow_interruptions=True,
    dots_size=0,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 22px); font-weight: 600; }",
        "inline:.axis.y text { transform: translate(-14px, 0); font-weight: 600; }",
        f"inline:.serie-{N_STEPS + 1} .line {{ stroke-width: 4px !important; stroke: {INK_SOFT} !important; }}",
        f"inline:.text-overlay text.label {{ font-size: 40px !important; fill: {INK} !important; font-weight: 600; "
        "transform: translate(-40px, -39px); }",
        "inline:.titles .title { font-weight: bold; }",
        "inline:.titles .plot_title { font-size: 66px !important; }",
    ],
)
chart._fill = lambda points: points  # cells are closed shapes: no fill down to the axis
for k, shape in enumerate(steps):
    chart.add(f"step {k}", shape, fill=True, show_dots=False, stroke_style={"width": 1})
chart.add(SHARE_GAP, missing or [None], fill=True, show_dots=False)
chart.add("Clustering tree", links, show_dots=False, stroke_style={"width": 4, "linecap": "round", "linejoin": "round"})
chart.add("Color bar ticks", tick_labels, stroke=False, show_dots=True)
chart.add("Color bar title", title_labels, stroke=False, show_dots=True)
chart.add("Cells", hover, stroke=False, show_dots=True)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
