""" anyplot.ai
stem-basic: Basic Stem Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


sys.path = [p for p in sys.path if not p.endswith("/python")]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series uses position 1
BRAND = "#009E73"

# Constants
BASELINE = 0  # stems run from this level

# Columns: set these to your table's column names
SAMPLE = "Sample index"  # role: x
AMPLITUDE = "Amplitude"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# Discrete signal samples (damped oscillation)
np.random.seed(42)
n_points = 30
t = np.arange(n_points)
df = pd.DataFrame({SAMPLE: t, AMPLITUDE: np.exp(-0.1 * t) * np.sin(0.5 * t) * 2 + np.random.randn(n_points) * 0.1})

# Plot: reads only df and the constants above
source = ColumnDataSource(df)

W, H = 3200, 1800
y_lo = min(df[AMPLITUDE].min(), BASELINE)
y_hi = max(df[AMPLITUDE].max(), BASELINE)
y_pad = (y_hi - y_lo) * 0.15
p = figure(
    width=W,
    height=H,
    title="stem-basic · python · bokeh · anyplot.ai",
    x_axis_label=SAMPLE,
    y_axis_label=AMPLITUDE,
    y_range=Range1d(start=y_lo - y_pad, end=y_hi + y_pad),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Baseline
p.line(
    x=[df[SAMPLE].min() - 0.5, df[SAMPLE].max() + 0.5], y=[BASELINE, BASELINE], line_width=3, color=INK_SOFT, alpha=0.6
)

# Stems: thin vertical segments from the baseline to each value
p.segment(x0=SAMPLE, y0=BASELINE, x1=SAMPLE, y1=AMPLITUDE, source=source, line_width=4, color=BRAND, alpha=0.85)

# Markers at the data values
markers = p.scatter(x=SAMPLE, y=AMPLITUDE, source=source, size=25, color=BRAND)

# Hover tooltip on markers (HTML output)
p.add_tools(
    HoverTool(renderers=[markers], tooltips=[(SAMPLE, f"@{{{SAMPLE}}}"), (AMPLITUDE, f"@{{{AMPLITUDE}}}{{0.00}}")])
)

# Style
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Save: HTML via bokeh, PNG via a headless Chrome screenshot of that HTML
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
