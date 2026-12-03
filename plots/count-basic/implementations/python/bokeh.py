"""anyplot.ai
count-basic: Basic Count Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
CATEGORY = "Product Category"  # role: category
COUNT = "Number of Orders"  # derived: occurrences per category
SHARE = "Share of Orders (%)"  # derived: percentage of all orders

# Data - order counts across product categories in an e-commerce store
np.random.seed(7)
orders = np.random.choice(
    ["Electronics", "Clothing", "Home & Garden", "Books", "Sports", "Toys", "Beauty", "Groceries"],
    size=500,
    p=[0.22, 0.18, 0.15, 0.13, 0.10, 0.08, 0.08, 0.06],
)
df = pd.DataFrame({CATEGORY: orders})

# Plot
counts = df[CATEGORY].value_counts().rename(COUNT).rename_axis(CATEGORY).reset_index()
counts[SHARE] = counts[COUNT] / counts[COUNT].sum() * 100
source = ColumnDataSource(counts)
p = figure(
    x_range=list(counts[CATEGORY]),
    width=3200,
    height=1800,
    title="count-basic · python · bokeh · anyplot.ai",
    x_axis_label=CATEGORY,
    y_axis_label=COUNT,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=50,
)

bars = p.vbar(
    x=CATEGORY,
    top=COUNT,
    source=source,
    width=0.7,
    fill_color=IMPRINT_PALETTE[0],
    fill_alpha=1.0,
    line_color=INK_SOFT,
    line_width=2,
)

# Hover detail for the interactive HTML only
p.add_tools(
    HoverTool(
        renderers=[bars],
        tooltips=[("Category", f"@{{{CATEGORY}}}"), ("Orders", f"@{{{COUNT}}}"), ("Share", f"@{{{SHARE}}}{{0.0}}%")],
    )
)

# Count labels above bars
p.add_layout(
    LabelSet(
        x=CATEGORY,
        y=COUNT,
        text=COUNT,
        source=source,
        text_align="center",
        text_baseline="bottom",
        y_offset=10,
        text_font_size="32pt",
        text_color=INK_SOFT,
    )
)

# Chrome
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.major_tick_out = 8
p.xaxis.major_label_standoff = 24
p.xaxis.major_label_orientation = 0.5
p.y_range.start = 0
p.y_range.end = counts[COUNT].max() * 1.15
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save
script_dir = Path(__file__).parent
html_path = script_dir / f"plot-{THEME}.html"
png_path = script_dir / f"plot-{THEME}.png"

output_file(str(html_path))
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
driver.get(f"file://{html_path.resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(str(png_path))
driver.quit()
