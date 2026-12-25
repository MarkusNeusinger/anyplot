""" anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-25
"""

import os
import sys
import time
from pathlib import Path


_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
FLOW_ALPHA = 0.45 if THEME == "light" else 0.65  # dark bg needs more opacity to keep ribbons visible

# Imprint palette — the first source always gets #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
NEUTRAL = INK  # theme-adaptive anchor for target nodes — structural, not categorical

# Constants
NODE_WIDTH = 8  # layout units, 0-100 across the plot
NODE_GAP = 3
PADDING_Y = 5
SWEEPS = 4  # barycenter passes over both columns

# Columns: set these to your table's column names
SOURCE = "Find type"  # role: source
TARGET = "Destination"  # role: target
VALUE = "Boxes"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
# Invented boxes of finds from one excavation, sent on to four destinations
df = pd.DataFrame(
    {
        SOURCE: ["Pottery"] * 4 + ["Animal bone"] * 3 + ["Roof tile"] * 3 + ["Flint"] * 4 + ["Metal"] * 3,
        TARGET: [
            "Museum store",
            "Lab study",
            "Reburied",
            "Conservation",
            "Museum store",
            "Lab study",
            "Reburied",
            "Museum store",
            "Lab study",
            "Reburied",
            "Museum store",
            "Lab study",
            "Reburied",
            "Conservation",
            "Museum store",
            "Lab study",
            "Conservation",
        ],
        VALUE: [70, 35, 20, 5, 25, 30, 10, 10, 5, 60, 30, 15, 5, 5, 10, 10, 45],
    }
)

# Plot: reads only df and the constants above
sources = list(df[SOURCE].unique())
targets = list(df[TARGET].unique())

# Source colors follow encounter order, independent of the stacking order below
source_colors = {s: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, s in enumerate(sources)}

source_totals = df.groupby(SOURCE, sort=False)[VALUE].sum()
target_totals = df.groupby(TARGET, sort=False)[VALUE].sum()


# Crossing-minimization: each node's position converges toward the weighted-average
# position of the nodes it connects to, so ribbons cross less.
def barycenter_order(this_side, other_order, this_col, other_col):
    other_index = {name: i for i, name in enumerate(other_order)}
    scores = {}
    for name in this_side:
        rows = df[df[this_col] == name]
        scores[name] = (rows[other_col].map(other_index) * rows[VALUE]).sum() / rows[VALUE].sum()
    return sorted(this_side, key=lambda n: scores[n])


ordered_sources = list(sources)
ordered_targets = list(targets)
for _ in range(SWEEPS):
    ordered_targets = barycenter_order(ordered_targets, ordered_sources, TARGET, SOURCE)
    ordered_sources = barycenter_order(ordered_sources, ordered_targets, SOURCE, TARGET)


def column_scale(order, totals):
    """Layout units per TWh that fit this column between the paddings, gaps included."""
    return (100 - 2 * PADDING_Y - (len(order) - 1) * NODE_GAP) / totals.sum()


# One value scale for both columns, so a link is equally wide at both ends
VALUE_SCALE = min(column_scale(ordered_sources, source_totals), column_scale(ordered_targets, target_totals))


def stack_nodes(order, totals, x):
    """Stack nodes top to bottom, centered in the column; node height is proportional to its total."""
    used = totals.sum() * VALUE_SCALE + (len(order) - 1) * NODE_GAP
    nodes, y = {}, (100 - used) / 2
    for name in order:
        height = totals[name] * VALUE_SCALE
        nodes[name] = {"x": x, "y": y, "height": height, "value": totals[name]}
        y += height + NODE_GAP
    return nodes


source_nodes = stack_nodes(ordered_sources, source_totals, 0)
target_nodes = stack_nodes(ordered_targets, target_totals, 100 - NODE_WIDTH)

# Stack the links at every bar in the order of the bars at their other end, so links
# that share a bar never cross: ranks give each flow its slot, bottom of the bar first.
source_rank = {n: i for i, n in enumerate(ordered_sources)}
target_rank = {n: i for i, n in enumerate(ordered_targets)}
y_in_source, y_in_target = {}, {}
for src in sources:
    rows = df[df[SOURCE] == src].sort_values(by=TARGET, key=lambda c: c.map(target_rank))
    offset = 0.0
    for idx, value in zip(rows.index, rows[VALUE], strict=True):
        y_in_source[idx] = offset
        offset += value / source_totals[src] * source_nodes[src]["height"]
for tgt in targets:
    rows = df[df[TARGET] == tgt].sort_values(by=SOURCE, key=lambda c: c.map(source_rank))
    offset = 0.0
    for idx, value in zip(rows.index, rows[VALUE], strict=True):
        y_in_target[idx] = offset
        offset += value / target_totals[tgt] * target_nodes[tgt]["height"]

# Build flow ribbons as bezier patches so the HoverTool can read each flow
flow_xs, flow_ys = [], []
t = np.linspace(0, 1, 60)
for idx, src, tgt, value in zip(df.index, df[SOURCE], df[TARGET], df[VALUE], strict=True):
    src_node = source_nodes[src]
    tgt_node = target_nodes[tgt]

    src_flow_height = value / source_totals[src] * src_node["height"]
    tgt_flow_height = value / target_totals[tgt] * tgt_node["height"]

    x0 = src_node["x"] + NODE_WIDTH
    y0_bottom = src_node["y"] + y_in_source[idx]
    y0_top = y0_bottom + src_flow_height

    x1 = tgt_node["x"]
    y1_bottom = tgt_node["y"] + y_in_target[idx]
    y1_top = y1_bottom + tgt_flow_height

    cx0 = x0 + (x1 - x0) * 0.4
    cx1 = x0 + (x1 - x0) * 0.6
    x_path = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * cx0 + 3 * (1 - t) * t**2 * cx1 + t**3 * x1
    y_bottom = (1 - t) * y0_bottom + t * y1_bottom
    y_top = (1 - t) * y0_top + t * y1_top

    flow_xs.append(list(x_path) + list(x_path[::-1]))
    flow_ys.append(list(y_top) + list(y_bottom[::-1]))

flow_cds = ColumnDataSource(
    {
        "patch_x": flow_xs,
        "patch_y": flow_ys,
        "flow_source": df[SOURCE].tolist(),
        "flow_target": df[TARGET].tolist(),
        "flow_value": df[VALUE].tolist(),
        "tip": [f"{s} → {g}: {v} boxes" for s, g, v in zip(df[SOURCE], df[TARGET], df[VALUE], strict=True)],
        "flow_color": [source_colors[s] for s in df[SOURCE]],
    }
)

# Nodes (sources + targets) as one ColumnDataSource for hover + rendering
all_nodes = [(n, SOURCE, source_nodes[n], source_colors[n]) for n in ordered_sources] + [
    (n, TARGET, target_nodes[n], NEUTRAL) for n in ordered_targets
]
nodes_cds = ColumnDataSource(
    {
        "tip": [f"{n}: {d['value']} boxes" for n, _, d, _ in all_nodes],
        "x_min": [d["x"] for _, _, d, _ in all_nodes],
        "x_max": [d["x"] + NODE_WIDTH for _, _, d, _ in all_nodes],
        "y_min": [d["y"] for _, _, d, _ in all_nodes],
        "y_max": [d["y"] + d["height"] for _, _, d, _ in all_nodes],
        "total": [d["value"] for _, _, d, _ in all_nodes],
        "fill": [c for _, _, _, c in all_nodes],
    }
)

# Style: canonical 3200x1800 landscape canvas
p = figure(
    width=3200,
    height=1800,
    title="Excavation Finds · sankey-basic · python · bokeh · anyplot.ai",
    # Generous L/R x_range margin — Label text clips at the frame/range boundary,
    # not the canvas edge, so overflow room must live in x_range, not min_border_*.
    x_range=(-33, 137),
    y_range=(1, 100),
    tools="",
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px above the canvas
    min_border_bottom=60,
    min_border_left=60,
    min_border_top=110,
    min_border_right=60,
)

flow_renderer = p.patches(
    xs="patch_x",
    ys="patch_y",
    source=flow_cds,
    fill_color="flow_color",
    fill_alpha=FLOW_ALPHA,
    line_color="flow_color",
    # More opaque, slightly thicker stroke than the fill so a ribbon's own edge
    # stays traceable through alpha-blended crossings.
    line_alpha=0.9,
    line_width=1.5,
)

node_renderer = p.quad(
    left="x_min",
    right="x_max",
    bottom="y_min",
    top="y_max",
    source=nodes_cds,
    fill_color="fill",
    fill_alpha=0.92,
    line_color=PAGE_BG,
    line_width=2,
)

# Hover text is as large as the node labels and takes the theme's colors
hover_html = (
    f'<div style="font-size:34pt;font-family:helvetica;color:{INK};background:{PAGE_BG};padding:6px 12px">@tip</div>'
)
p.add_tools(HoverTool(renderers=[flow_renderer], tooltips=hover_html))
p.add_tools(HoverTool(renderers=[node_renderer], tooltips=hover_html))

# Node labels — source labels sit left of the bars, target labels right of them
for name, _, node, _ in all_nodes:
    on_left = node["x"] < target_nodes[ordered_targets[0]]["x"]
    p.add_layout(
        Label(
            x=node["x"] - 1.5 if on_left else node["x"] + NODE_WIDTH + 1.5,
            y=node["y"] + node["height"] / 2,
            text=f"{name} ({node['value']} boxes)",
            text_font_size="34pt",
            text_align="right" if on_left else "left",
            text_baseline="middle",
            text_color=INK,
            text_font="helvetica",
        )
    )

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.title.text_font = "helvetica"

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save — write the interactive HTML, then screenshot it with headless Chrome.
# bokeh.io.export_png is avoided here (unreliable chromedriver resolution);
# Selenium + CDP viewport pinning matches the exact 3200x1800 canvas.
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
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
# Zero out the default page margin/background so no stray edge pixel of the
# browser's default white page bleeds through around the themed canvas.
driver.execute_script(
    f"document.documentElement.style.background='{PAGE_BG}';"
    f"document.body.style.background='{PAGE_BG}';"
    "document.body.style.margin='0';"
    "document.body.style.overflow='hidden';"
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
