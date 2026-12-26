"""anyplot.ai
ternary-basic: Basic Ternary Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Created: 2026-12-02
"""

import os
import time
from pathlib import Path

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

# Imprint palette: a single series uses position 1
BRAND = "#009E73"

# Constants
GRID_STEP = 20  # percent between grid lines and edge ticks

# Columns: set these to your table's column names
SAND = "Sand"  # role: component_a
SILT = "Silt"  # role: component_b
CLAY = "Clay"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
# Soil composition samples (percent), each row sums to 100
np.random.seed(42)
raw = np.random.dirichlet(alpha=[2, 2, 2], size=50) * 100
df = pd.DataFrame({SAND: raw[:, 0], SILT: raw[:, 1], CLAY: raw[:, 2]})


# Plot
def ternary_to_cartesian(a, b, c):
    """Map ternary parts to the equilateral triangle: a at bottom-left, b at bottom-right, c at the top."""
    total = a + b + c
    return (b + 0.5 * c) / total, (np.sqrt(3) / 2) * c / total


x_data, y_data = ternary_to_cartesian(df[SAND].to_numpy(), df[SILT].to_numpy(), df[CLAY].to_numpy())
source = ColumnDataSource(df.assign(tern_x=x_data, tern_y=y_data))

# Square canvas with equal x and y spans keeps the triangle equilateral.
p = figure(
    width=2400,
    height=2400,
    title="Soil Composition · ternary-basic · python · bokeh · anyplot.ai",
    x_range=(-0.12, 1.12),
    y_range=(-0.15, 1.09),
    tools=[],
    toolbar_location=None,  # the default toolbar would shrink the saved PNG
    min_border_left=60,
    min_border_right=60,
    min_border_top=60,
    min_border_bottom=60,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Triangle outline
corners = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)]
cx, cy = ternary_to_cartesian(*np.array(corners).T)
p.line(cx, cy, line_width=3, color=INK_SOFT)

# Grid: for each component, lines of constant share parallel to the opposite side
levels = np.arange(GRID_STEP, 100, GRID_STEP) / 100
for frac in levels:
    for hold in range(3):
        start, end = [0.0] * 3, [0.0] * 3
        start[hold] = end[hold] = frac
        start[(hold + 1) % 3] = 1 - frac
        end[(hold + 2) % 3] = 1 - frac
        gx, gy = ternary_to_cartesian(*np.array([start, end]).T)
        p.line(gx, gy, line_width=1.5, color=INK_SOFT, alpha=0.15)

# Edge ticks: bottom edge reads Sand, right edge reads Silt, left edge reads Clay,
# each counting down from 100 at its own vertex
tick_offset = 0.045
for pct in np.arange(0, 101, GRID_STEP):
    frac = pct / 100
    text = f"{round(100 - pct)}"
    edge_ticks = [
        (ternary_to_cartesian(1 - frac, frac, 0), (0, -tick_offset), "center", "top"),
        (ternary_to_cartesian(0, 1 - frac, frac), (tick_offset * 0.8, tick_offset * 0.5), "left", "middle"),
        (ternary_to_cartesian(frac, 0, 1 - frac), (-tick_offset * 0.8, tick_offset * 0.5), "right", "middle"),
    ]
    for (tx, ty), (dx, dy), align, baseline in edge_ticks:
        p.add_layout(
            Label(
                x=tx + dx,
                y=ty + dy,
                text=text,
                text_font_size="34pt",
                text_color=INK_SOFT,
                text_align=align,
                text_baseline=baseline,
            )
        )

# Vertex labels
label_offset = 0.08
vertex_labels = [
    (f"{SAND} (%)", -label_offset, -1.3 * label_offset, "top", "left"),
    (f"{SILT} (%)", 1 + label_offset, -1.3 * label_offset, "top", "right"),
    (f"{CLAY} (%)", 0.5, np.sqrt(3) / 2 + label_offset, "bottom", "center"),
]
for name, lx, ly, baseline, align in vertex_labels:
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=name,
            text_font_size="42pt",
            text_font_style="bold",
            text_color=INK,
            text_align=align,
            text_baseline=baseline,
        )
    )

# Samples
points = p.scatter(
    x="tern_x", y="tern_y", source=source, size=22, color=BRAND, fill_alpha=0.9, line_color=PAGE_BG, line_width=1.5
)

# Tooltips only on the sample points, not on the outline and grid lines
p.add_tools(
    HoverTool(
        renderers=[points],
        tooltips=[(SAND, f"@{{{SAND}}}{{0.0}}%"), (SILT, f"@{{{SILT}}}{{0.0}}%"), (CLAY, f"@{{{CLAY}}}{{0.0}}%")],
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

# Save HTML + PNG
output_file(f"plot-{THEME}.html")
save(p)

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
# Pin the viewport exactly: --window-size alone leaves a phantom title-bar height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white edge line shows through
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
