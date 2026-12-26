"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import textwrap
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column, row
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    FixedTicker,
    HoverTool,
    Legend,
    LegendItem,
    LinearColorMapper,
    PrintfTickFormatter,
    Range1d,
    Spacer,
)
from bokeh.plotting import figure
from bokeh.resources import CDN
from scipy.cluster.hierarchy import dendrogram, linkage
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"


# Imprint diverging ramp (imprint_div): matte red ↔ theme-adaptive midpoint ↔ blue, 256 stops
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_DIV256 = [ramp_color(DIV_FIELDS, k / 255) for k in range(256)]

# Palette: the full Imprint list in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
NO_KIND = "No kind"  # the group label of a row that fits no kind
# The kind strip sits next to a blue and red matrix, so it skips those two palette entries
KIND_COLORS = [c for c in IMPRINT_PALETTE if c not in ("#4467A3", "#AE3030")]

# Columns: set these to your table's labels
CHEESE = "Cheese"  # role: y
ATTRIBUTE = "Attribute"  # role: x
SCORE = "Panel score (z-score per attribute)"  # role: value
KIND = "Kind"  # role: row_group

# Data: replace this block with your own long table, one row per cheese and attribute, for example pd.read_csv("panel.csv")
rng = np.random.default_rng(3)
attributes = ["Salty", "Sour", "Creamy", "Nutty", "Earthy", "Fruity", "Tangy", "Buttery", "Sharp", "Smoky", "Sweet"]
attributes += ["Pungent"]
profiles = {  # typical taste of each kind, in the order of the attributes
    "Fresh": [-1.0, 1.2, 1.0, -0.8, -1.0, 0.8, 1.0, 0.2, -1.0, -0.6, 1.0, -1.0],
    "White rind": [0.0, -0.4, 1.4, -0.2, 0.9, -0.4, -0.6, 1.3, -0.8, -0.2, 0.2, 0.1],
    "Washed rind": [0.9, -0.2, 0.3, 0.3, 1.2, 0.2, -0.2, 0.4, 0.4, 0.9, -0.8, 1.5],
    "Hard": [1.0, -0.6, -1.0, 1.4, 0.0, -0.2, 0.4, -1.2, 1.4, 0.3, -0.6, -0.4],
}
names = iter(
    "Ashgrove Bramley Corrin Dunmere Elmsley Farthing Glenmoor Hollin Ivybrook Juniper Kestrel Larkfield Marlow "
    "Norwick Oakhurst Pennard Quillon Rowanby Selwick Thornby Underhill Vexley Wrenfield Yarrow".split()
)
fit = [1.0, 0.85, 0.7, 0.55, 0.4]  # how closely each cheese follows its kind: similarity is graded
cheeses, kinds, scores = [], [], []
for kind, profile in profiles.items():
    for strength in fit:
        cheeses.append(next(names))
        kinds.append(kind)
        scores.append(np.array(profile) * strength * 1.6 + rng.normal(0, 0.45, len(attributes)))
for _ in range(4):  # cheeses that fit no kind
    cheeses.append(next(names))
    kinds.append(NO_KIND)
    scores.append(rng.normal(0, 0.9, len(attributes)))

panel = np.array(scores)
panel = (panel - panel.mean(axis=0)) / panel.std(axis=0)  # z-score per attribute over all cheeses
df = pd.DataFrame(panel, columns=attributes)
df.insert(0, KIND, kinds)
df.insert(0, CHEESE, cheeses)
df = df.melt(id_vars=[CHEESE, KIND], var_name=ATTRIBUTE, value_name=SCORE)

# Plot: reads only df and the constants above
wide = df.pivot_table(index=CHEESE, columns=ATTRIBUTE, values=SCORE, aggfunc="mean", sort=False)
wide = wide.reindex(index=df[CHEESE].unique(), columns=df[ATTRIBUTE].unique())
matrix = wide.to_numpy(dtype=float)
n_rows, n_cols = matrix.shape
kind_of = df.drop_duplicates(CHEESE).set_index(CHEESE)[KIND].astype(object).fillna(NO_KIND)

# Ward clustering with Euclidean distance; a missing cell is filled with its row mean for clustering only
filled = np.where(np.isnan(matrix), np.nanmean(matrix, axis=1, keepdims=True), matrix)
filled = np.where(np.isnan(filled), np.nanmean(filled, axis=0, keepdims=True), filled)  # a row with no value at all
row_dendro = dendrogram(linkage(filled, method="ward", metric="euclidean"), no_plot=True)
col_dendro = dendrogram(linkage(filled.T, method="ward", metric="euclidean"), no_plot=True)
row_order = row_dendro["leaves"]
col_order = col_dendro["leaves"]
ordered = wide.iloc[row_order, col_order]

# First clustered row at the top: row leaf k sits at y = n_rows - 1 - k, column leaf k at x = k
cells = df.copy()
cells["x"] = cells[ATTRIBUTE].map({label: k for k, label in enumerate(ordered.columns)})
cells["y"] = cells[CHEESE].map({label: n_rows - 1 - k for k, label in enumerate(ordered.index)})
source = ColumnDataSource(cells)

limit = float(np.ceil(np.nanmax(np.abs(matrix))))
mapper = LinearColorMapper(palette=IMPRINT_DIV256, low=-limit, high=limit, nan_color=PAGE_BG)

# Kind strip: one cell per row, in the plot's own frame between the row tree and the matrix
kinds_present = [k for k in kind_of.unique() if k != NO_KIND]
kind_color = {k: KIND_COLORS[i % len(KIND_COLORS)] for i, k in enumerate(kinds_present)}
kind_color[NO_KIND] = INK_MUTED
STRIP = 0.45  # strip width in column units
strip = ColumnDataSource(
    {
        "x": [-0.5 - STRIP / 2] * n_rows,
        "y": [n_rows - 1 - k for k in range(n_rows)],
        "color": [kind_color[kind_of[label]] for label in ordered.index],
    }
)

# Layout on a 2400 × 2400 canvas: title band, column dendrogram band, then row dendrogram + heatmap
TITLE_H, DENDRO, CB_W = 140, 440, 360
HEAT_W, HEAT_H = 2400 - DENDRO - CB_W, 2400 - TITLE_H - DENDRO
# The right border holds the row names; the left one stays closed so the trees touch the strip
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 0, 300, 10, 240

x_range = Range1d(-0.5 - STRIP, n_cols - 0.5)
y_range = Range1d(-0.5, n_rows - 0.5)

heatmap = figure(
    width=HEAT_W,
    height=HEAT_H,
    x_range=x_range,
    y_range=y_range,
    x_axis_label=ATTRIBUTE,
    y_axis_label=CHEESE,
    y_axis_location="right",
    toolbar_location=None,
    tools="",
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)
cell_glyphs = heatmap.rect(
    x="x",
    y="y",
    width=1,
    height=1,
    source=source,
    fill_color={"field": SCORE, "transform": mapper},
    line_color=PAGE_BG,
    line_width=1.5,
)
heatmap.rect(x="x", y="y", width=STRIP, height=1, source=strip, fill_color="color", line_color=PAGE_BG, line_width=1.5)
heatmap.add_tools(
    HoverTool(
        renderers=[cell_glyphs],
        tooltips=(
            '<div style="font-size: 34pt; line-height: 1.3">'
            f"<b>@{{{CHEESE}}}</b><br>@{{{KIND}}}<br>@{{{ATTRIBUTE}}}: @{{{SCORE}}}{{0.00}}"
            "</div>"
        ),
    )
)

# Tick labels name each row and column at its own cell
heatmap.xaxis.ticker = FixedTicker(ticks=list(range(n_cols)))
heatmap.xaxis.major_label_overrides = {k: str(label) for k, label in enumerate(ordered.columns)}
heatmap.xaxis.major_label_orientation = np.pi / 4
heatmap.yaxis.ticker = FixedTicker(ticks=list(range(n_rows)))
heatmap.yaxis.major_label_overrides = {n_rows - 1 - k: str(label) for k, label in enumerate(ordered.index)}

for axis in (heatmap.xaxis, heatmap.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = None
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
# Rotated attribute labels need a smaller size than the cheese labels to keep a gap between neighbours
heatmap.xaxis.major_label_text_font_size = "30pt"
heatmap.grid.grid_line_color = None
heatmap.outline_line_color = None
heatmap.background_fill_color = PAGE_BG
heatmap.border_fill_color = PAGE_BG

# Color bar in its own column at the right, its title above it
cb_fig = figure(
    width=CB_W,
    height=HEAT_H,
    x_range=(0, 1),
    y_range=(0, 1),
    toolbar_location=None,
    tools="",
    min_border_left=0,
    min_border_right=0,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)
cb_fig.text(
    x=[0.02],
    y=[1.0],
    text=[textwrap.fill(SCORE, 11)],
    text_font_size="34pt",
    text_color=INK,
    text_align="left",
    text_baseline="top",
)
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=7),
    formatter=PrintfTickFormatter(format="%.0f"),
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=None,
    label_standoff=14,
    width=50,
    height=900,
    location=(10, 340),
    padding=0,
    bar_line_color=None,
    border_line_color=None,
    background_fill_color=PAGE_BG,
)
cb_fig.add_layout(color_bar)

# Column dendrogram (top): scipy places leaf k at 10k + 5, which maps to heatmap column x = k
col_heights = np.array(col_dendro["dcoord"])
col_dendro_fig = figure(
    width=HEAT_W,
    height=DENDRO,
    x_range=x_range,
    y_range=Range1d(0, col_heights.max() * 1.05),
    toolbar_location=None,
    tools="",
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=20,
    min_border_bottom=10,
)
col_dendro_fig.multi_line(
    xs=[list((np.array(xs) - 5) / 10) for xs in col_dendro["icoord"]],
    ys=[list(ys) for ys in col_dendro["dcoord"]],
    line_color=INK_SOFT,
    line_width=3,
)

# Row dendrogram (left), root on the left: leaf k maps to heatmap row y = n_rows - 1 - k
row_heights = np.array(row_dendro["dcoord"])
row_dendro_fig = figure(
    width=DENDRO,
    height=HEAT_H,
    x_range=Range1d(row_heights.max() * 1.05, 0),
    y_range=y_range,
    toolbar_location=None,
    tools="",
    min_border_left=20,
    min_border_right=0,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)
row_dendro_fig.multi_line(
    xs=[list(xs) for xs in row_dendro["dcoord"]],
    ys=[list(n_rows - 1 - (np.array(ys) - 5) / 10) for ys in row_dendro["icoord"]],
    line_color=INK_SOFT,
    line_width=3,
)

# Legend of the kind strip, in the corner above the row tree
legend_fig = figure(width=DENDRO, height=DENDRO, x_range=(0, 1), y_range=(0, 1), toolbar_location=None, tools="")
legend_items = []
for kind in [*kinds_present, *([NO_KIND] if NO_KIND in set(kind_of) else [])]:
    swatch = legend_fig.rect(x=[-1], y=[-1], width=0.1, height=0.1, fill_color=kind_color[kind])
    legend_items.append(LegendItem(label=kind, renderers=[swatch]))
legend = Legend(
    items=legend_items,
    title=KIND,
    location="center",
    title_text_font_size="34pt",
    title_text_color=INK,
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    label_standoff=14,
    spacing=4,
    padding=10,
    background_fill_color=PAGE_BG,
    border_line_color=None,
)
legend_fig.add_layout(legend)

for fig in (col_dendro_fig, row_dendro_fig, legend_fig, cb_fig):
    fig.axis.visible = False
    fig.grid.grid_line_color = None
    fig.outline_line_color = None
    fig.background_fill_color = PAGE_BG
    fig.border_fill_color = PAGE_BG

# Title band spanning the full canvas
title = "heatmap-clustered · python · bokeh · anyplot.ai"
title_fig = figure(width=2400, height=TITLE_H, x_range=(0, 1), y_range=(0, 1), toolbar_location=None, tools="")
title_fig.text(
    x=[0.5],
    y=[0.4],
    text=[title],
    text_font_size=f"{round(50 * min(1.0, 67 / len(title)))}pt",
    text_align="center",
    text_baseline="middle",
    text_color=INK,
)
title_fig.axis.visible = False
title_fig.grid.grid_line_color = None
title_fig.outline_line_color = None
title_fig.background_fill_color = PAGE_BG
title_fig.border_fill_color = PAGE_BG

layout = column(
    title_fig, row(legend_fig, col_dendro_fig, Spacer(width=CB_W, height=DENDRO)), row(row_dendro_fig, heatmap, cb_fig)
)

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html")
save(layout, resources=CDN, title=title)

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
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
