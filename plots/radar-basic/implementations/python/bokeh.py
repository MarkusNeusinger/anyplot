"""anyplot.ai
radar-basic: Basic Radar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Legend, LegendItem, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette (canonical order) - theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_MAX = 10  # habitat points run from 0 (poor) to 10 (natural)
RING_STEP = 2
RINGS = list(range(RING_STEP, SCALE_MAX + 1, RING_STEP))  # value-scale rings 2, 4, 6, 8, 10
RING_PX = 900  # pixel radius of the outermost ring: an 1800 px circle on the 2400 px canvas
LABEL_R = SCALE_MAX * 1.07  # axis-name radius, just outside the outermost ring
SUBTITLE = "Habitat points of one stream reach, from 0 (poor) to 10 (natural)"

# Columns: set these to your table's column names
ATTRIBUTE = "Attribute"  # role: category
SCORES = ["Before restoration", "Four years after"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("habitat.csv")
df = pd.DataFrame(
    {
        ATTRIBUTE: ["Clear water", "Pools", "Riffles", "Bank stability", "Bank plants", "Shade"],
        SCORES[0]: [5, 3, 6, 2, 3, 2],
        SCORES[1]: [8, 7, 7, 6, 8, 5],
    }
)

# Plot: reads only df and the constants above
categories = df[ATTRIBUTE].tolist()
n_categories = len(categories)
# spokes start at the top and run clockwise in the order of the table
angles = (np.pi / 2 - np.linspace(0, 2 * np.pi, n_categories, endpoint=False)).tolist()

W = H = 2400
FRAME_W, FRAME_H = W - 40, 2060  # plot frame in px; the unit is the same on both axes so rings stay round
unit = RING_PX / SCALE_MAX  # pixels per habitat point
x_lim, y_lim = FRAME_W / 2 / unit, FRAME_H / 2 / unit
p = figure(
    width=W,
    height=H,
    frame_width=FRAME_W,
    frame_height=FRAME_H,
    title="radar-basic · python · bokeh · anyplot.ai",
    x_range=(-x_lim, x_lim),
    y_range=(-y_lim, y_lim),
    tools="",
    toolbar_location=None,  # avoids the ~30-50px toolbar row shrinking the saved PNG
    min_border_top=20,
    min_border_bottom=20,
    min_border_left=20,
    min_border_right=20,
)

# Concentric rings at 2/4/6/8/10
theta = np.linspace(0, 2 * np.pi, 200)
for r in RINGS:
    p.line(r * np.cos(theta), r * np.sin(theta), line_color=INK, line_alpha=0.18, line_width=2)

# Axis spokes from center to each category
for angle in angles:
    p.line(
        [0, SCALE_MAX * np.cos(angle)], [0, SCALE_MAX * np.sin(angle)], line_color=INK, line_alpha=0.18, line_width=2
    )

# Filled polygons for each series
patches = []
legend_items = []
hover_renderers = []
edges = []
for i, name in enumerate(SCORES):
    values = df[name].tolist()
    angles_closed = angles + [angles[0]]
    values_closed = values + [values[0]]
    x = [v * np.cos(a) for v, a in zip(values_closed, angles_closed, strict=True)]
    y = [v * np.sin(a) for v, a in zip(values_closed, angles_closed, strict=True)]
    edges.append(np.column_stack([x, y]))
    color = IMPRINT_PALETTE[i]
    source = ColumnDataSource(
        data={"x": x, "y": y, "series": [name] * len(x), "axis": [*categories, categories[0]], "score": values_closed}
    )
    patch = p.patch("x", "y", source=source, fill_color=color, fill_alpha=0.2, line_color=color, line_width=5)
    patches.append((patch, source, color))

# Corner markers go on top of every fill so each keeps its own color
for (patch, source, color), name in zip(patches, SCORES, strict=True):
    scatter = p.scatter("x", "y", source=source, size=32, color=color, line_color=PAGE_BG, line_width=2)
    legend_items.append(LegendItem(label=str(name), renderers=[patch, scatter]))
    hover_renderers.append(scatter)


def segment_distance(pt, a, b):
    """Distance from point pt to the segment a-b."""
    ab = b - a
    t = np.clip(np.dot(pt - a, ab) / np.dot(ab, ab), 0, 1)
    return np.linalg.norm(pt - (a + t * ab))


# Each ring value sits on its ring in the sector between two spokes where the polygon outlines stay farthest away
mid_angles = [(a + b) / 2 for a, b in zip(angles, angles[1:] + [angles[0] - 2 * np.pi], strict=True)]
ring_x, ring_y = [], []
for r in RINGS:
    best = max(
        mid_angles,
        key=lambda m, r=r: min(
            segment_distance(np.array([r * np.cos(m), r * np.sin(m)]), e[k], e[k + 1])
            for e in edges
            for k in range(len(e) - 1)
        ),
    )
    ring_x.append(r * np.cos(best))
    ring_y.append(r * np.sin(best))
scale_labels = LabelSet(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(data={"x": ring_x, "y": ring_y, "text": [str(r) for r in RINGS]}),
    text_font_size="28pt",
    text_align="center",
    text_baseline="middle",
    text_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    background_fill_alpha=1.0,
)
p.add_layout(scale_labels)

# Axis names outside the outermost ring
for angle, cat in zip(angles, categories, strict=True):
    c, s = np.cos(angle), np.sin(angle)
    p.text(
        x=[LABEL_R * c],
        y=[LABEL_R * s],
        text=[cat],
        text_font_size="32pt",
        text_align="center" if abs(c) < 0.15 else ("left" if c > 0 else "right"),
        text_baseline="bottom" if s > 0.85 else ("top" if s < -0.85 else "middle"),
        text_color=INK,
    )

# Hover on the corners: series, attribute and points in text about as large as the axis names
hover = HoverTool(
    renderers=hover_renderers,
    tooltips=(
        "<div style='font-size:32pt; padding:8px'>"
        "<div style='font-weight:bold'>@series</div>"
        "<div>@axis: @score points</div>"
        "</div>"
    ),
)
p.add_tools(hover)

# Legend and subtitle: the panel stacks outward from the plot, so the legend goes first
legend = Legend(items=legend_items, location="center", orientation="horizontal")
legend.label_text_font_size = "30pt"
legend.glyph_height = 40
legend.glyph_width = 40
legend.spacing = 40
legend.padding = 14
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
legend.label_text_color = INK_SOFT
legend.background_fill_alpha = 0.9
p.add_layout(legend, "above")
p.add_layout(
    Title(text=SUBTITLE, text_font_size="30pt", text_color=INK_SOFT, text_font_style="normal", align="center"), "above"
)

# Style the plot
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Write the interactive HTML (required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot it with headless Chrome - export_png's chromedriver probe is
# unreliable in this environment, so render via Selenium instead.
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
# Headless Chrome's --window-size sets the OUTER window; pin the viewport
# exactly via CDP so the screenshot matches W x H precisely.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
