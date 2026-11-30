""" anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import HoverTool, LinearColorMapper, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint diverging ramp for fields (colored cells fill the plot): blue (cold) -> page -> red (warm)
DIV_FIELDS = [(0.0, "#4467A3"), (0.5, PAGE_BG), (1.0, "#AE3030")]

# Columns: set these to your table's column names
YEAR = "Year"  # role: year
ANOMALY = "Temperature anomaly (°C)"  # role: anomaly

# Data: replace this block with your own table, for example df = pd.read_csv("anomalies.csv")
# Synthetic global temperature anomalies (1850-2024) relative to a 1961-1990 baseline
np.random.seed(42)
years = np.arange(1850, 2025)
base_trend = np.concatenate(
    [
        np.linspace(-0.3, -0.2, 60),
        np.linspace(-0.2, -0.1, 40),
        np.linspace(-0.1, 0.0, 25),
        np.linspace(0.0, 0.4, 25),
        np.linspace(0.4, 1.2, 25),
    ]
)
df = pd.DataFrame({YEAR: years, ANOMALY: base_trend + np.random.normal(0, 0.1, len(years))})

# Plot
canvas_w, canvas_h = 3200, 1800


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Symmetric color range centered at 0
vmax = math.ceil(df[ANOMALY].abs().max() * 10) / 10
palette = [ramp_color(DIV_FIELDS, k / 255) for k in range(256)]
color_mapper = LinearColorMapper(palette=palette, low=-vmax, high=vmax)

first_year, n_years = df[YEAR].min(), len(df)

p = figure(
    width=canvas_w,
    height=canvas_h,
    title="heatmap-stripes-climate · python · bokeh · anyplot.ai",
    tools="",
    toolbar_location=None,
    x_range=Range1d(first_year, first_year + n_years),
    y_range=Range1d(0, 1),
    min_border_left=0,
    min_border_right=0,
    min_border_top=110,  # room for the 50pt title
    min_border_bottom=0,  # no x-axis: stripes reach the bottom edge
)

# One row x n_years columns image: seamless, equal-width stripes
p.image(image=[df[ANOMALY].to_numpy().reshape(1, -1)], x=first_year, y=0, dw=n_years, dh=1, color_mapper=color_mapper)

# Pure color encoding: no axes, ticks, labels or gridlines
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.align = "center"
p.title.text_color = INK
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Hover for the HTML artifact
p.add_tools(HoverTool(tooltips=[(YEAR, "$x{0}"), (ANOMALY, "@image{+0.00}")]))

# Save
output_file(f"plot-{THEME}.html")
save(p, title="Climate Warming Stripes")

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={canvas_w},{canvas_h + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride",
    {"width": canvas_w, "height": canvas_h, "deviceScaleFactor": 1, "mobile": False},
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
