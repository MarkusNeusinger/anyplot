""" anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import io
import os
import sys
import time
from pathlib import Path


# Remove script directory from sys.path to avoid shadowing the bokeh package
sys.path = [p for p in sys.path if Path(p).resolve() != Path(__file__).resolve().parent]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, CrosshairTool, CustomJSHover, HoverTool
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column name
FINISH_TIME = "Finish Time (minutes)"  # role: values
PROPORTION = "Cumulative Proportion of Runners"  # computed below the Data block

# Data: marathon finish times for 300 recreational runners
# (replace with your own table, for example df = pd.read_csv("times.csv"))
np.random.seed(42)
df = pd.DataFrame({FINISH_TIME: np.random.normal(loc=240, scale=32, size=300)})

# Plot
# ECDF: sort the observations, each one lifts the curve by 1/n
ecdf = df[[FINISH_TIME]].dropna().sort_values(FINISH_TIME).reset_index(drop=True)
n_obs = len(ecdf)
ecdf[PROPORTION] = np.arange(1, n_obs + 1) / n_obs
source = ColumnDataSource(ecdf)

# 3200×1800 landscape canvas (hard rule)
title = "Marathon Finish Times · ecdf-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=FINISH_TIME,
    y_axis_label=PROPORTION,
    y_range=(0, ecdf[PROPORTION].max() * 1.05),
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# ECDF step line: step-after matches the 1/n jump at each observation
step_renderer = p.step(
    x=FINISH_TIME, y=PROPORTION, source=source, line_width=5, line_color=IMPRINT_PALETTE[0], mode="after"
)

# Custom JS hover formatters: show the runner count alongside the percentage
fmt_time = CustomJSHover(code="return value.toFixed(0) + ' min'")
fmt_pct = CustomJSHover(
    code=f"""
    const pct = (value * 100).toFixed(1);
    const runners = Math.round(value * {n_obs});
    return pct + '% — ' + runners + '/{n_obs} runners';
"""
)

# Interactive tools in the HTML artifact
p.add_tools(
    HoverTool(
        renderers=[step_renderer],
        tooltips=[("Finish Time", f"@{{{FINISH_TIME}}}{{custom}}"), ("Cumulative", f"@{{{PROPORTION}}}{{custom}}")],
        formatters={f"@{{{FINISH_TIME}}}": fmt_time, f"@{{{PROPORTION}}}": fmt_pct},
        mode="vline",
    )
)
p.add_tools(CrosshairTool(dimensions="both", line_color=INK_SOFT, line_alpha=0.45))

# Typography: canonical Bokeh sizing for 3200×1800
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

# Grid: y-only, subtle; no box outline
p.outline_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Save: HTML artifact, then screenshot via headless Chrome (Selenium 4)
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H + 200)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")
