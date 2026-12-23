""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LinearAxis, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: bars take position 1, the line position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BAR_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
MONTH = "Month"  # role: period
THROUGHPUT = "Container throughput (thousand TEU)"  # role: bar_value
BERTH_WAIT = "Average vessel waiting time at berth (hours)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("terminal.csv")
np.random.seed(42)
months = pd.date_range("2025-01-01", periods=12, freq="MS")
season = np.array([0.88, 0.84, 0.95, 0.98, 1.02, 1.05, 1.08, 1.12, 1.10, 1.06, 1.01, 0.93])
throughput = 214 * season + np.random.normal(0, 4, 12)
berth_wait = 6.5 + 9.0 * (season - 0.84) ** 1.6 * 8 + np.random.normal(0, 0.8, 12)
df = pd.DataFrame({MONTH: months.strftime("%b %Y"), THROUGHPUT: throughput.round(1), BERTH_WAIT: berth_wait.round(1)})

# Plot: reads only df and the constants above
month_labels = [str(month) for month in df[MONTH]]
periods = list(dict.fromkeys(month_labels))
source = ColumnDataSource(df)
source.data[MONTH] = month_labels

bar_top = df[THROUGHPUT].max()
wait_low, wait_high = df[BERTH_WAIT].min(), df[BERTH_WAIT].max()
wait_pad = max((wait_high - wait_low) * 0.18, abs(wait_high) * 0.05, 0.5)

title = "bar-line-dual-axis · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    x_range=periods,
    y_range=Range1d(0, bar_top * 1.15),
    title=title,
    x_axis_label=MONTH,
    y_axis_label=THROUGHPUT,
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=190,
    min_border_top=120,
    min_border_right=190,
)
p.extra_y_ranges = {"wait": Range1d(wait_low - wait_pad, wait_high + wait_pad)}
p.add_layout(LinearAxis(y_range_name="wait", axis_label=BERTH_WAIT), "right")

bars = p.vbar(
    x=MONTH,
    top=THROUGHPUT,
    width=0.68,
    source=source,
    fill_color=BAR_COLOR,
    line_color=PAGE_BG,
    line_width=2,
    fill_alpha=0.92,
)
p.line(x=MONTH, y=BERTH_WAIT, source=source, y_range_name="wait", line_color=LINE_COLOR, line_width=7)
points = p.scatter(
    x=MONTH,
    y=BERTH_WAIT,
    source=source,
    y_range_name="wait",
    size=34,
    fill_color=LINE_COLOR,
    line_color=INK,
    line_width=3,
)

p.add_tools(
    HoverTool(renderers=[bars], tooltips=[(MONTH, f"@{{{MONTH}}}"), (THROUGHPUT, f"@{{{THROUGHPUT}}}{{0.0}}")]),
    HoverTool(renderers=[points], tooltips=[(MONTH, f"@{{{MONTH}}}"), (BERTH_WAIT, f"@{{{BERTH_WAIT}}}{{0.0}}")]),
)

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

left_axis, right_axis = p.yaxis[0], p.yaxis[1]
for axis in (p.xaxis[0], left_axis, right_axis):
    axis.axis_label_text_font_size = "42pt"
    axis.major_label_text_font_size = "34pt"
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_color = INK_SOFT
    axis.minor_tick_line_color = None
    axis.major_tick_line_color = None
    axis.axis_label_standoff = 28

p.xaxis.axis_label_text_color = INK
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_label_standoff = 18

# Each value axis carries its mark's color, so the reader knows which scale to use
left_axis.axis_label_text_color = BAR_COLOR
left_axis.axis_line_color = BAR_COLOR
left_axis.axis_line_width = 6
right_axis.axis_label_text_color = LINE_COLOR
right_axis.axis_line_color = LINE_COLOR
right_axis.axis_line_width = 6

# Gridlines belong to the column axis only
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_width = 2

# Save
output_file(f"plot-{THEME}.html", title=title)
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
