""" anyplot.ai
step-basic: Basic Step Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme - Imprint palette theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SALES = "Cumulative sales (units)"  # role: y
MONTH_NAME = "Month name"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        MONTH: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        SALES: [15, 28, 42, 55, 71, 89, 102, 118, 135, 156, 172, 195],
        MONTH_NAME: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    }
)

# Plot
source = ColumnDataSource(df)
W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="step-basic · python · bokeh · anyplot.ai",
    x_axis_label=MONTH,
    y_axis_label=SALES,
    tools="",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Step line (after/post mode - value holds until the next change occurs)
p.step(x=MONTH, y=SALES, source=source, line_width=4, color=BRAND, mode="after")

# Markers at data points to highlight where changes occur
marker_glyph = p.scatter(x=MONTH, y=SALES, source=source, size=26, color=BRAND, line_color=PAGE_BG, line_width=3)

# Hover - Bokeh's signature interactive feature, surfaces exact month/value pairs
hover = HoverTool(
    renderers=[marker_glyph], tooltips=[(MONTH, f"@{{{MONTH_NAME}}}"), (SALES, f"@{{{SALES}}}")], mode="mouse"
)
p.add_tools(hover)

# Style - text sizes for 3200x1800 px canvas
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Chrome - axes and ticks
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Grid - subtle solid lines
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Background - no outline frame, keeps the composition clean
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save - write the interactive HTML, then screenshot it with headless Chrome
# (bokeh.io.export_png probes a chromedriver snap shim that fails on this box)
output_file(f"plot-{THEME}.html")
save(p)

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
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
# Pin the viewport exactly via CDP - headless Chrome's --window-size sets the
# OUTER window, which still reserves a phantom title-bar height even headless.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
