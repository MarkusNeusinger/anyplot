""" anyplot.ai
rug-basic: Basic Rug Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file's directory from shadowing the installed bokeh package
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set this to your table's column name
RESPONSE = "Response Time (ms)"  # role: values
DENSITY = "Density"  # axis title of the density curve

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
np.random.seed(42)
cache_hits = np.random.normal(85, 12, 60)  # Fast responses
cache_misses = np.random.normal(180, 20, 40)  # Slower responses
df = pd.DataFrame({RESPONSE: np.concatenate([cache_hits, cache_misses])})

# Plot
values = df[RESPONSE].to_numpy()
x_lo, x_hi = np.nanmin(values) - 20, np.nanmax(values) + 20

# KDE curve
kde = stats.gaussian_kde(values[~np.isnan(values)], bw_method=0.3)
x_smooth = np.linspace(x_lo, x_hi, 500)
kde_y = kde(x_smooth)

# Rug ticks sit just below y=0
rug_top = 0.0
rug_bottom = -kde_y.max() * 0.07
rug_mid = (rug_top + rug_bottom) / 2

# Sources
kde_source = ColumnDataSource(data={"x": x_smooth, "y": kde_y})
rug_source = ColumnDataSource(
    data={"x": values, "y0": np.full(len(values), rug_bottom), "y1": np.full(len(values), rug_top)}
)
rug_hover_source = ColumnDataSource(data={"x": values, "y_mid": np.full(len(values), rug_mid)})

# Figure — 3200×1800 landscape
p = figure(
    width=3200,
    height=1800,
    title="rug-basic · python · bokeh · anyplot.ai",
    x_axis_label=RESPONSE,
    y_axis_label=DENSITY,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# KDE density — filled area plus edge line
p.varea(x="x", y1=0, y2="y", source=kde_source, fill_color=BRAND, fill_alpha=0.25)
p.line("x", "y", source=kde_source, line_color=BRAND, line_width=4.5)

# Rug ticks along the x-axis — thin line_width keeps individual ticks
# distinguishable even where the fast-response cluster packs densely
p.segment(x0="x", y0="y0", x1="x", y1="y1", source=rug_source, line_color=BRAND, line_width=2.5, line_alpha=0.75)

# Invisible scatter over the rug ticks — hit target for hover, showcasing
# Bokeh's interactive strength (exact response time per observation)
rug_hits = p.scatter(x="x", y="y_mid", source=rug_hover_source, size=24, fill_alpha=0, line_alpha=0)
hover = HoverTool(renderers=[rug_hits], tooltips=[(RESPONSE, "@x{0.0}")], mode="vline")
p.add_tools(hover)

# Axis ranges
p.x_range = Range1d(x_lo, x_hi)
p.y_range = Range1d(rug_bottom * 2.0, kde_y.max() * 1.35)

# Text sizing — canonical bokeh values for 3200×1800
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # drop the frame for a cleaner, less "default" look

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium 4 / Selenium Manager), viewport pinned to the canvas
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
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
