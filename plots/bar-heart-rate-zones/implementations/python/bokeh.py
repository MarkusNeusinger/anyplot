""" anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os
import sys
import time
from pathlib import Path


# Remove current dir from import path so bokeh.py doesn't shadow the bokeh package
sys.path = [p for p in sys.path if p != "" and not (os.path.isfile(os.path.join(p, "bokeh.py")) if p else False)]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, LabelSet, Range1d, SingleIntervalTicker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic exception: conventional heart rate zone colors map to Imprint roles
# Z1→grey (Imprint muted), Z2→blue, Z3→green (brand), Z4→orange (nearest Imprint hue, ochre), Z5→red
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Columns: set these to your table's column names
ZONE = "Heart rate zone"  # role: zone
MINUTES = "Time (minutes)"  # role: minutes
HR_RANGE = "Heart rate range"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv")
# 60-minute tempo run, one row per zone in Z1 to Z5 order
df = pd.DataFrame(
    {
        ZONE: ["Z1 Recovery", "Z2 Endurance", "Z3 Aerobic", "Z4 Threshold", "Z5 Maximum"],
        MINUTES: [8, 22, 15, 12, 3],
        HR_RANGE: ["< 115 bpm", "115–138 bpm", "138–152 bpm", "152–166 bpm", "> 166 bpm"],
    }
)

# Plot: reads only df and the constants above
df["color"] = [
    ZONE_COLORS[i] if i < len(ZONE_COLORS) else IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))
]
df["duration"] = df[MINUTES].map(lambda m: f"{m:g} min")
source = ColumnDataSource(df)

# Title — fontsize scaled for length (default 50pt for ~67-char title)
title = "60-Minute Tempo Run · bar-heart-rate-zones · python · bokeh · anyplot.ai"
title_fontsize = f"{max(34, round(50 * 67 / len(title)))}pt"

# Figure — 3200×1800 landscape (toolbar_location=None avoids height drift)
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=list(df[ZONE]),
    y_range=Range1d(start=0, end=df[MINUTES].max() * 1.23),
    x_axis_label=ZONE,
    y_axis_label=MINUTES,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

p.vbar(x=ZONE, top=MINUTES, width=0.65, source=source, color="color", line_color=None)

# Duration label just above each bar, heart rate range above it
p.add_layout(
    LabelSet(
        x=ZONE,
        y=MINUTES,
        text="duration",
        source=source,
        y_offset=12,
        text_align="center",
        text_baseline="bottom",
        text_font_size="36pt",
        text_font_style="bold",
        text_color=INK,
    )
)
p.add_layout(
    LabelSet(
        x=ZONE,
        y=MINUTES,
        text=HR_RANGE,
        source=source,
        y_offset=72,
        text_align="center",
        text_baseline="bottom",
        text_font_size="26pt",
        text_color=INK_SOFT,
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = title_fontsize
p.title.text_color = INK
p.title.text_font_style = "normal"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.yaxis.ticker = SingleIntervalTicker(interval=5)
p.ygrid.ticker = p.yaxis.ticker

# Save HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium 4 / Selenium Manager)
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
# Pin the viewport exactly (headless reserves a phantom title-bar height)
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
