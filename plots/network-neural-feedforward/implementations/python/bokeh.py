""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per layer type, in the order the types appear
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 8  # a wider layer draws half of these above and half below a vertical ellipsis

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A bearing-fault classifier: 24 vibration and temperature features in, four fault classes out
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Sensor features", "Hidden 1", "Hidden 2", "Hidden 3", "Fault class"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [24, 64, 32, 16, 4],
        ACTIVATION: [None, "ReLU", "ReLU", "tanh", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER, kind="stable").reset_index(drop=True)
types = list(layers[LAYER_TYPE].dropna().unique())
type_color = dict(zip(types, IMPRINT_PALETTE, strict=False))

# Unit positions: each column centered on y = 0, one slot per drawn circle plus one for the ellipsis
nodes, ellipses, columns = [], [], []
for x, row in layers.iterrows():
    units = row[UNITS]
    n_units = int(units) if pd.notna(units) else 1
    truncated = n_units > MAX_DRAWN
    slots = MAX_DRAWN + 1 if truncated else n_units
    gap = MAX_DRAWN // 2 if truncated else None
    ys = [(slots - 1) / 2 - k for k in range(slots) if k != gap]
    columns.append(ys)
    if truncated:
        ellipses += [(x, (slots - 1) / 2 - gap + d) for d in (-0.28, 0.0, 0.28)]
    activation = row[ACTIVATION]
    for y in ys:
        nodes.append(
            {
                "x": x,
                "y": y,
                LAYER_NAME: row[LAYER_NAME],
                LAYER_TYPE: row[LAYER_TYPE],
                UNITS: f"{n_units:,}" if pd.notna(units) else "unknown",
                ACTIVATION: activation if pd.notna(activation) and str(activation) else "none",
            }
        )
node_table = pd.DataFrame(nodes)

# Links: every drawn circle to every drawn circle of the next layer, never inside a layer
x0, y0, x1, y1 = [], [], [], []
for x in range(len(columns) - 1):
    for ya in columns[x]:
        for yb in columns[x + 1]:
            x0.append(x)
            y0.append(ya)
            x1.append(x + 1)
            y1.append(yb)

half_height = max(max(abs(y) for y in ys) for ys in columns)
title = "Bearing Fault Classifier · network-neural-feedforward · python · bokeh · anyplot.ai"
title_size = round(50 * min(1.0, 67 / len(title)))

p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    x_range=Range1d(-0.55, len(layers) - 0.45),
    y_range=Range1d(-half_height - 1.9, half_height + 1.5),
    min_border_bottom=40,
    min_border_left=60,
    min_border_top=110,
    min_border_right=60,
)

p.segment(x0=x0, y0=y0, x1=x1, y1=y1, line_color=INK_MUTED, line_alpha=0.28, line_width=2.5)

unit_marks = []
for layer_type in types:
    rows = ColumnDataSource(node_table[node_table[LAYER_TYPE] == layer_type])
    mark = p.scatter(
        x="x",
        y="y",
        source=rows,
        size=78,
        fill_color=type_color.get(layer_type, INK_MUTED),
        line_color=PAGE_BG,
        line_width=5,
        legend_label=f"{str(layer_type).capitalize()} layer",
    )
    unit_marks.append(mark)

if ellipses:
    p.scatter(x=[e[0] for e in ellipses], y=[e[1] for e in ellipses], size=14, color=INK_SOFT, line_color=None)

# Layer labels: name above each column, true width and activation below it
name_labels = ColumnDataSource(
    {"x": list(range(len(layers))), "y": [half_height + 0.85] * len(layers), "text": layers[LAYER_NAME].astype(str)}
)
detail_labels = ColumnDataSource(
    {
        "x": list(range(len(layers))),
        "y": [-half_height - 0.85] * len(layers),
        "text": [
            (f"{int(u):,} units" if pd.notna(u) else "units unknown") + (f"\n{a}" if pd.notna(a) and str(a) else "")
            for u, a in zip(layers[UNITS], layers[ACTIVATION], strict=True)
        ],
    }
)
p.text(
    x="x",
    y="y",
    text="text",
    source=name_labels,
    text_font_size="38pt",
    text_font_style="bold",
    text_color=INK,
    text_align="center",
    text_baseline="bottom",
)
p.text(
    x="x",
    y="y",
    text="text",
    source=detail_labels,
    text_font_size="32pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="top",
    text_line_height=1.3,
)

p.add_tools(
    HoverTool(
        tooltips=[(LAYER_NAME, f"@{{{LAYER_NAME}}}"), (UNITS, f"@{{{UNITS}}}"), (ACTIVATION, f"@{{{ACTIVATION}}}")],
        renderers=unit_marks,
    )
)

# Style: no data axes, ticks or grid
p.axis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = f"{title_size}pt"
p.title.align = "center"

p.add_layout(p.legend[0], "below")
p.legend.orientation = "horizontal"
p.legend.location = "center"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 90
p.legend.glyph_width = 90
p.legend.label_standoff = 16
p.legend.spacing = 60
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.0
p.legend.border_line_color = None
p.legend.label_text_color = INK_SOFT

# Save: interactive HTML, then a headless Chrome screenshot of it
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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
