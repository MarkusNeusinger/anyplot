"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
import os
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
# Layout in the XY chart's 0-100 data units (both axes); pixels per unit follow from the 3200 x 1800 canvas
PX_X, PX_Y = 29.27, 15.08
# pygal prints point labels this far (in pixels) right of and above where the same point draws a line, so labels are moved back
LABEL_SHIFT_PX = (-44, 43)
ROW_DEND = (2, 14)  # x extent of the row dendrogram, leaves at the right edge
MATRIX_X = (15, 72)  # x extent of the cells
COL_DEND = (80, 98)  # y extent of the column dendrogram, leaves at the bottom edge
MATRIX_Y = (20, 78)  # y extent of the cells
CELL_GAP_PX = 4  # page-colored gap between cells
BAR_X, BAR_Y, BAR_STEPS = (91, 94), (28, 70), 60  # colorbar extent and number of color steps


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
DRUG = "Drug"  # role: y
CELL_LINE = "Cell line"  # role: x
SENSITIVITY = "Sensitivity (log IC50)"  # role: value

# Data: replace this block with your own long table, for example df = pd.read_csv("ic50.csv")
np.random.seed(42)

drugs = [
    "Paclitaxel",
    "Doxorubicin",
    "Cisplatin",
    "Gemcitabine",
    "5-Fluorouracil",
    "Irinotecan",
    "Bortezomib",
    "Sorafenib",
    "Sunitinib",
    "Erlotinib",
    "Gefitinib",
    "Lapatinib",
]
cell_lines = ["A549", "HCT116", "HT29", "MCF7", "MDA231", "OVCAR3", "SKOV3", "SW480", "U87", "KHOS"]

sensitivity = np.zeros((len(drugs), len(cell_lines)))

# Chemotherapy drugs: higher sensitivity (lower IC50) in epithelial-origin lung/colon lines
for i in [0, 1, 2, 3, 4, 5]:
    for j in [0, 1, 2, 7]:
        sensitivity[i, j] = np.random.randn() * 0.6 - 1.2
    for j in [3, 4]:
        sensitivity[i, j] = np.random.randn() * 0.6 + 0.9
    for j in [5, 6, 8, 9]:
        sensitivity[i, j] = np.random.randn() * 0.7

# Targeted drugs: strongest response in the EGFR-mutant lines
for i in [6, 7, 8, 9, 10, 11]:
    for j in [8, 9]:
        sensitivity[i, j] = np.random.randn() * 0.5 - 1.3
    for j in [0, 1, 2, 3]:
        sensitivity[i, j] = np.random.randn() * 0.5 + 0.5
    for j in [4, 5, 6, 7]:
        sensitivity[i, j] = np.random.randn() * 0.6

df = pd.DataFrame(
    {
        DRUG: np.repeat(drugs, len(cell_lines)),
        CELL_LINE: np.tile(cell_lines, len(drugs)),
        SENSITIVITY: sensitivity.ravel(),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DRUG, columns=CELL_LINE, values=SENSITIVITY, sort=False, dropna=False)
# Clustering order only: a missing cell is imputed with its row mean for the distances
filled = table.apply(lambda row: row.fillna(row.mean()), axis=1).fillna(0.0)
row_dend = dendrogram(linkage(pdist(filled.to_numpy()), method="ward"), no_plot=True)
col_dend = dendrogram(linkage(pdist(filled.to_numpy().T), method="ward"), no_plot=True)
clustered = table.iloc[row_dend["leaves"], col_dend["leaves"]]
values = clustered.to_numpy()
n_rows, n_cols = values.shape
limit = float(np.nanmax(np.abs(values)))

cell_w = (MATRIX_X[1] - MATRIX_X[0]) / n_cols
cell_h = (MATRIX_Y[1] - MATRIX_Y[0]) / n_rows
cell_px = cell_h * PX_Y - CELL_GAP_PX  # stroke width of one cell, drawn as a thick horizontal segment


def dendrogram_links(dend):
    """Dendrogram links as (position, depth) pairs in 0-1: leaves sit at the cell centres, depth 1 is the root."""
    n_leaves = len(dend["leaves"])
    top = max(max(d) for d in dend["dcoord"])
    return [
        list(zip([c / (n_leaves * 10) for c in ic], [d / top for d in dc], strict=True))
        for ic, dc in zip(dend["icoord"], dend["dcoord"], strict=True)
    ]


def text_series(items):
    """Invisible points that carry a label each: pygal prints the label centred on the point."""
    corners = [{"value": (0, 0)}, {"value": (100, 100)}]  # pin the data extent to the 0-100 range the layout assumes
    dx, dy = LABEL_SHIFT_PX[0] / PX_X, LABEL_SHIFT_PX[1] / PX_Y
    return corners + [{"value": (x + dx, y + dy), "label": text} for x, y, text in items]


series = []  # (name, points, color, stroke width in px)
for k, link in enumerate(dendrogram_links(row_dend)):  # leaves at the right edge, root on the left
    points = [
        (ROW_DEND[1] - (ROW_DEND[1] - ROW_DEND[0]) * d, MATRIX_Y[1] - (MATRIX_Y[1] - MATRIX_Y[0]) * p) for p, d in link
    ]
    series.append((f"Row link {k}", points, INK_SOFT, 4))
for k, link in enumerate(dendrogram_links(col_dend)):  # leaves at the bottom edge, root on top
    points = [
        (MATRIX_X[0] + (MATRIX_X[1] - MATRIX_X[0]) * p, COL_DEND[0] + (COL_DEND[1] - COL_DEND[0]) * d) for p, d in link
    ]
    series.append((f"Column link {k}", points, INK_SOFT, 4))

# Cells: one thick segment per cell, colored by the diverging ramp, centred on zero
cell_len = cell_w * PX_X - CELL_GAP_PX
for i in range(n_rows):
    y = MATRIX_Y[1] - (i + 0.5) * cell_h
    for j in range(n_cols):
        if math.isnan(values[i, j]):
            continue  # a missing cell stays uncolored
        x = MATRIX_X[0] + (j + 0.5) * cell_w
        half = cell_len / PX_X / 2
        color = ramp_color(DIV_FIELDS, (values[i, j] + limit) / (2 * limit))
        series.append(
            (f"{clustered.index[i]} / {clustered.columns[j]}", [(x - half, y), (x + half, y)], color, cell_px)
        )

# Colorbar: stacked thick segments from +limit (top) to -limit (bottom)
bar_step_h = (BAR_Y[1] - BAR_Y[0]) / BAR_STEPS
for k in range(BAR_STEPS):
    y = BAR_Y[1] - (k + 0.5) * bar_step_h
    color = ramp_color(DIV_FIELDS, 1 - (k + 0.5) / BAR_STEPS)
    series.append((f"Color step {k}", [(BAR_X[0], y), (BAR_X[1], y)], color, bar_step_h * PX_Y + 1.5))

row_labels = [(81.5, MATRIX_Y[1] - (i + 0.5) * cell_h, str(name)) for i, name in enumerate(clustered.index)]
col_labels = [(MATRIX_X[0] + (j + 0.5) * cell_w, 14, str(name)) for j, name in enumerate(clustered.columns)]
bar_mid = (BAR_X[0] + BAR_X[1]) / 2
bar_labels = [
    (97.6, BAR_Y[1], f"{limit:+.1f}"),
    (97.6, (BAR_Y[0] + BAR_Y[1]) / 2, f"{0.0:+.1f}"),
    (97.6, BAR_Y[0], f"{-limit:+.1f}"),
    (bar_mid, BAR_Y[1] + 8, "Sensitivity"),
    (bar_mid, BAR_Y[1] + 4, "(log IC50)"),
]
labels = row_labels + col_labels + bar_labels

title = "heatmap-clustered · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple([color for _, _, color, _ in series] + [INK]),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    stroke_width=2.5,
    opacity="1",
    opacity_hover="1",
)
# pygal's .reactive rule sets one width and a stroke opacity of .8 on every path; let each series keep its own
KEEP_SERIES_STROKE = "inline:.line.reactive{stroke-width:inherit !important;stroke-opacity:1 !important}"
# pygal prints point labels at 10 px, left-aligned and colored by series: size, center and ink them as the tick labels
LABEL_TEXT = f"inline:.text-overlay text.label{{font-size:40px !important;text-anchor:middle;fill:{INK} !important;font-weight:600}}"

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=CELL_LINE,
    y_title=DRUG,
    show_legend=False,
    margin=40,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    range=(0, 100),
    xrange=(0, 100),
    print_labels=True,
    css=["file://style.css", "file://graph.css", KEEP_SERIES_STROKE, LABEL_TEXT],
)
for name, points, _, width in series:
    chart.add(name, points, stroke_style={"width": width, "linecap": "butt", "linejoin": "round"})
chart.add("Labels", text_series(labels), stroke=False, show_dots=True, dots_size=0.1)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
