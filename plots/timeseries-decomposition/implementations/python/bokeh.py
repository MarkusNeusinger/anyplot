"""anyplot.ai
timeseries-decomposition: Time Series Decomposition Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import column
from bokeh.models import ColumnDataSource, DataRange1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from statsmodels.tsa.seasonal import seasonal_decompose


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: Imprint positions 1-4 colour the four components in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEASON_LENGTH = 12  # observations per seasonal cycle (monthly data, annual cycle)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
PASSENGERS = "Passengers (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
n_months = 120  # 10 years of monthly observations
trend = np.linspace(100, 250, n_months)  # upward trend in thousands of passengers
seasonal_pattern = 30 * np.sin(2 * np.pi * np.arange(n_months) / 12)  # annual seasonality
noise = np.random.normal(0, 10, n_months)
df = pd.DataFrame(
    {DATE: pd.date_range(start="2018-01-01", periods=n_months, freq="MS"), PASSENGERS: trend + seasonal_pattern + noise}
)

# Plot: reads only df and the constants above
series = df.set_index(DATE)[PASSENGERS].interpolate(limit_direction="both")  # decomposition needs gap-free input
period = max(2, min(SEASON_LENGTH, len(series) // 2))
decomposition = seasonal_decompose(series, model="additive", period=period)
components = pd.DataFrame(
    {
        "Original": series,
        "Trend": decomposition.trend,
        "Seasonal": decomposition.seasonal,
        "Residual": decomposition.resid,
    }
).reset_index()
source = ColumnDataSource(components)

# Title and panel heights add up to the 3200x1800 canvas; the bottom panel also holds the date axis
W, H = 3200, 1800
panel_names = ["Original", "Trend", "Seasonal", "Residual"]
heights = [440, 400, 400, H - 440 - 400 - 400]
title = "timeseries-decomposition · python · bokeh · anyplot.ai"
panel_titles = [f"Original Series · {title}", "Trend Component", "Seasonal Component", "Residual Component"]

shared_x = DataRange1d()  # one time range links pan and zoom of all panels
panels = []
for i, (name, panel_title, height) in enumerate(zip(panel_names, panel_titles, heights, strict=True)):
    is_last = i == len(panel_names) - 1
    p = figure(
        width=W,
        height=height,
        x_axis_type="datetime",
        title=panel_title,
        y_axis_label=PASSENGERS,
        x_axis_label=DATE if is_last else None,
        toolbar_location=None,
        min_border_left=210,
        min_border_right=60,
        min_border_top=20,
        min_border_bottom=170 if is_last else 20,
        x_range=shared_x,
    )
    p.line(DATE, name, source=source, line_width=4, color=IMPRINT_PALETTE[i])

    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = INK_SOFT
    p.title.text_color = INK
    p.title.text_font_size = "28pt"
    p.title.text_font_style = "bold"
    p.xaxis.axis_label_text_color = INK
    p.yaxis.axis_label_text_color = INK
    p.xaxis.axis_label_text_font_size = "32pt"
    p.yaxis.axis_label_text_font_size = "24pt"
    p.xaxis.major_label_text_color = INK_SOFT
    p.yaxis.major_label_text_color = INK_SOFT
    p.xaxis.major_label_text_font_size = "30pt"
    p.yaxis.major_label_text_font_size = "30pt"
    p.xaxis.axis_line_color = INK_SOFT
    p.yaxis.axis_line_color = INK_SOFT
    p.xaxis.major_tick_line_color = INK_SOFT
    p.yaxis.major_tick_line_color = INK_SOFT
    p.xgrid.grid_line_color = INK
    p.ygrid.grid_line_color = INK
    p.xgrid.grid_line_alpha = 0.08
    p.ygrid.grid_line_alpha = 0.12
    if not is_last:
        p.xaxis.visible = False
    panels.append(p)

layout = column(*panels, spacing=0)

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
save(layout)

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
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
