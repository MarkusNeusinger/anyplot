""" anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Remove script directory from sys.path to avoid shadowing the bokeh package
sys.path = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]

from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, LabelSet
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
BRAND_GREEN = "#009E73"

# Data: 9x9 Sudoku puzzle (0 = empty); replace with your own square grid
grid = [
    [0, 0, 0, 2, 6, 0, 7, 0, 1],
    [6, 8, 0, 0, 7, 0, 0, 9, 0],
    [1, 9, 0, 0, 0, 4, 5, 0, 0],
    [8, 2, 0, 1, 0, 0, 0, 4, 0],
    [0, 0, 4, 6, 0, 2, 9, 0, 0],
    [0, 5, 0, 0, 0, 3, 0, 2, 8],
    [0, 0, 9, 3, 0, 0, 0, 7, 4],
    [0, 4, 0, 0, 5, 0, 0, 3, 6],
    [7, 0, 3, 0, 1, 8, 0, 0, 0],
]

# Plot
n = len(grid)
box = round(n**0.5)

# Alternating box fills: brand-green tint (stronger in dark mode) on every other box
BOX_TINT_ALPHA = 0.10 if THEME == "light" else 0.20
box_rects = {"x": [], "y": [], "fill_color": [], "fill_alpha": []}
for box_row in range(box):
    for box_col in range(box):
        box_rects["x"].append(box_col * box + box / 2)
        box_rects["y"].append((box - 1 - box_row) * box + box / 2)
        tinted = (box_row + box_col) % 2 == 0
        box_rects["fill_color"].append(BRAND_GREEN if tinted else PAGE_BG)
        box_rects["fill_alpha"].append(BOX_TINT_ALPHA if tinted else 1.0)
box_source = ColumnDataSource(box_rects)

# Given numbers in brand green; empty cells (0) get no label
number_rows = {"x": [], "y": [], "text": []}
for row in range(n):
    for col in range(n):
        if grid[row][col] != 0:
            number_rows["x"].append(col + 0.5)
            number_rows["y"].append(n - 1 - row + 0.5)
            number_rows["text"].append(str(grid[row][col]))
numbers = ColumnDataSource(number_rows)

# Thin cell lines and thick box boundaries
thin_rows = {"x0": [], "y0": [], "x1": [], "y1": []}
for i in range(n + 1):
    thin_rows["x0"].extend([0, i])
    thin_rows["y0"].extend([i, 0])
    thin_rows["x1"].extend([n, i])
    thin_rows["y1"].extend([i, n])
thin_lines = ColumnDataSource(thin_rows)
thick_rows = {"x0": [], "y0": [], "x1": [], "y1": []}
for i in range(0, n + 1, box):
    thick_rows["x0"].extend([0, i])
    thick_rows["y0"].extend([i, 0])
    thick_rows["x1"].extend([n, i])
    thick_rows["y1"].extend([i, n])
thick_lines = ColumnDataSource(thick_rows)

# Title — correct format with language token; 42 chars < 67 baseline, no scaling
title = "sudoku-basic · python · bokeh · anyplot.ai"
title_len = len(title)
ratio = 67 / title_len if title_len > 67 else 1.0
title_pt = f"{round(50 * ratio)}pt"

# Plot — 2400×2400 square canvas (canonical 1:1 for symmetric grid)
p = figure(
    width=2400,
    height=2400,
    x_range=(-0.25, n + 0.25),
    y_range=(-0.25, n + 0.25),
    title=title,
    tools="",
    toolbar_location=None,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    min_border_top=120,
    min_border_bottom=80,
    min_border_left=80,
    min_border_right=80,
)

# Draw alternating box tints first (underneath grid lines)
p.rect(
    x="x",
    y="y",
    width=box,
    height=box,
    fill_color="fill_color",
    fill_alpha="fill_alpha",
    line_color=None,
    source=box_source,
)

# Thin cell lines, then thick box boundaries on top
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=thin_lines, line_width=3, line_color=INK)
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", source=thick_lines, line_width=10, line_color=INK)

# Centered bold numbers — text_color per-glyph from source (brand green for given clues)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=numbers,
        text_font_size="50pt",
        text_font_style="bold",
        text_align="center",
        text_baseline="middle",
        text_color=BRAND_GREEN,
    )
)

# Style — hide all axis/grid chrome; center the title
p.title.text_font_size = title_pt
p.title.align = "center"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

# Save HTML artifact
output_file(f"plot-{THEME}.html", title=title)
save(p)

# Screenshot with headless Chrome; the viewport is pinned to the canvas via CDP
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
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
