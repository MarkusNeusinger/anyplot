"""anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os
import sys
import time
from pathlib import Path


# Remove script directory from sys.path to avoid shadowing the bokeh package
sys.path = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FINISH_TIME = "Finish time (minutes)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("finish_times.csv")
np.random.seed(42)
df = pd.DataFrame({FINISH_TIME: np.random.normal(loc=240, scale=32, size=300)})

# Plot: reads only df and the constants above
sorted_times = np.sort(df[FINISH_TIME].dropna().to_numpy())
n_obs = len(sorted_times)
# The curve starts at 0 on the smallest observation and rises by 1/n at each one
ecdf = ColumnDataSource(
    data={FINISH_TIME: np.concatenate([[sorted_times[0]], sorted_times]), "proportion": np.arange(n_obs + 1) / n_obs}
)

title = "Marathon Finish Times · ecdf-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=FINISH_TIME,
    y_axis_label="Cumulative proportion of runners",
    y_range=(0, 1.05),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# ECDF step line: step-after keeps the curve flat between observations
step = p.step(x=FINISH_TIME, y="proportion", source=ecdf, line_width=5, line_color=IMPRINT_PALETTE[0], mode="after")
p.add_tools(
    HoverTool(
        renderers=[step], tooltips=[(FINISH_TIME, f"@{{{FINISH_TIME}}}{{0.0}}"), ("Proportion", "@proportion{0.000}")]
    )
)

# Typography
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Chrome colors
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid: both directions, subtle, for reading percentiles; no box outline
p.outline_line_color = None
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.15

# Save: HTML artifact, then screenshot via headless Chrome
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
# Pin the viewport exactly: the headless window reserves phantom title-bar height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no light line shows along the canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
