""" anyplot.ai
line-markers: Line Plot with Markers
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import calendar
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MARKERS = [
    "circle",
    "square",
    "triangle",
    "diamond",
    "inverted_triangle",
    "hex",
    "star",
    "plus",
]  # one shape per series

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
Y_COLUMNS = ["Mean temperature (°C)"]  # role: y
TEMPERATURE = Y_COLUMNS[0]
STATION = "Weather station"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("stations.csv")
np.random.seed(42)
months = np.arange(1, 13)
base_temp = np.array([2, 4, 8, 12, 17, 21, 24, 23, 19, 13, 7, 3])
offsets = {"Valley Town": 0, "Coastal Port": 3, "Alpine Hut": -2}
df = pd.DataFrame(
    {
        MONTH: np.tile(months, len(offsets)),
        STATION: np.repeat(list(offsets), len(months)),
        TEMPERATURE: np.concatenate(
            [base_temp + shift + np.random.randn(len(months)) * 1.5 for shift in offsets.values()]
        ),
    }
)

# Plot: reads only df and the constants above
month_ticks = sorted(df[MONTH].dropna().unique())
p = figure(
    width=3200,
    height=1800,
    title="line-markers · python · bokeh · anyplot.ai",
    x_axis_label=MONTH,
    y_axis_label=TEMPERATURE,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

for i, station in enumerate(df[STATION].unique()):
    source = ColumnDataSource(df[df[STATION] == station])
    color = IMPRINT_PALETTE[i]
    p.line(x=MONTH, y=TEMPERATURE, source=source, line_width=5, color=color, legend_label=str(station))
    p.scatter(
        x=MONTH,
        y=TEMPERATURE,
        source=source,
        size=30,
        marker=MARKERS[i],
        fill_color=color,
        line_color=PAGE_BG,
        line_width=3,
        legend_label=str(station),
    )

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.ticker = month_ticks
p.xaxis.major_label_overrides = {m: calendar.month_abbr[int(m)] if 1 <= m <= 12 else f"{m:g}" for m in month_ticks}

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.legend.title = STATION
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 1.0
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save
output_file(f"plot-{THEME}.html")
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
