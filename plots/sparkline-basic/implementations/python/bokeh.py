""" anyplot.ai
sparkline-basic: Basic Sparkline
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: identical across themes; only chrome flips
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DAY = "Day"  # role: extra
SESSIONS = "Sessions per day"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("sessions.csv")
# Daily web-traffic sessions over 60 days: a launch bump, a mid-period dip and weekend dips.
np.random.seed(42)
day = np.arange(60)
trend = 100 + 0.6 * day
launch_bump = 25 * np.exp(-((day - 12) ** 2) / 30.0)
mid_decline = -22 * np.exp(-((day - 35) ** 2) / 60.0)
weekend = np.where(day % 7 >= 5, -10.0, 0.0)
noise = np.random.randn(len(day)) * 4
df = pd.DataFrame({DAY: day, SESSIONS: trend + launch_bump + mid_decline + weekend + noise})

# Plot: reads only df and the constants above
CANVAS_W, CANVAS_H = 3200, 1800
border_x = 150
frame_h = (CANVAS_W - 2 * border_x) // 4  # wide and short 4:1 plot area
border_top = (CANVAS_H - frame_h) // 2 + 40
border_bottom = CANVAS_H - frame_h - border_top

min_row = df.loc[df[SESSIONS].idxmin()]
max_row = df.loc[df[SESSIONS].idxmax()]
first_row, last_row = df.iloc[0], df.iloc[-1]

line_source = ColumnDataSource(df)
endpoint_source = ColumnDataSource(pd.DataFrame([first_row, last_row]))
extreme_source = ColumnDataSource(
    pd.DataFrame([min_row, max_row]).assign(color=[IMPRINT_PALETTE[1], IMPRINT_PALETTE[0]])
)

pad = 0.08 * (df[SESSIONS].max() - df[SESSIONS].min())
p = figure(
    width=CANVAS_W,
    height=CANVAS_H,
    title="sparkline-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    min_border_left=border_x,
    min_border_right=border_x,
    min_border_top=border_top,
    min_border_bottom=border_bottom,
    x_range=Range1d(df[DAY].min() - 1, df[DAY].max() + 1),
    y_range=Range1d(df[SESSIONS].min() - pad, df[SESSIONS].max() + pad),
)

# Sparkline minimalism: no axes, grid or frame
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.outline_line_alpha = 0
p.outline_line_width = 0

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

p.line(x=DAY, y=SESSIONS, source=line_source, line_width=5, color=IMPRINT_PALETTE[0])
p.scatter(x=DAY, y=SESSIONS, source=endpoint_source, size=30, color=INK_SOFT)
p.scatter(x=DAY, y=SESSIONS, source=extreme_source, size=40, color="color")

# Save: HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={CANVAS_W},{CANVAS_H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(CANVAS_W, CANVAS_H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride",
    {"width": CANVAS_W, "height": CANVAS_H, "deviceScaleFactor": 1, "mobile": False},
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
