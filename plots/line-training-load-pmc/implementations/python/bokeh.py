""" anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, Label, LinearAxis, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic mapping for PMC chart
TSB_FRESH = "#009E73"  # brand green — positive form (fresh)
CTL_COLOR = "#4467A3"  # blue — fitness / chronic load
ATL_COLOR = "#C475FD"  # lavender — fatigue / acute load
TSB_TIRED = "#AE3030"  # matte red — negative form (fatigued)

# Constants
TAPER_DAYS = 21  # the closing days of the season in which load is progressively reduced
DAY_MS = 86_400_000  # bokeh datetime axes count milliseconds

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: extra
ATL = "Fatigue (ATL)"  # role: extra
TSB = "Form (TSB)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv")
np.random.seed(42)
n_days = 180
dates = pd.date_range(start="2025-01-06", periods=n_days, freq="D")

# Realistic TSS: 3-week build + 1-week recovery cycles, taper at the end
tss = np.zeros(n_days)
for i in range(n_days):
    week = i // 7
    day_in_week = i % 7
    week_in_block = week % 4
    load_factor = [0.70, 0.85, 1.00, 0.45][week_in_block]

    if day_in_week == 6:
        base = np.random.uniform(0, 20)
    elif day_in_week in [1, 4]:
        base = np.random.uniform(90, 150) * load_factor
    else:
        base = np.random.uniform(35, 75) * load_factor

    tss[i] = max(0, base + np.random.normal(0, 8))

# Three-week taper before the target race
tss[n_days - 21 : n_days - 10] *= 0.55
tss[n_days - 10 :] *= 0.25

# CTL (42-day EWMA) and ATL (7-day EWMA)
ctl_alpha = 1 - np.exp(-1 / 42)
atl_alpha = 1 - np.exp(-1 / 7)

ctl = np.zeros(n_days)
atl = np.zeros(n_days)
ctl[0] = tss[0] * ctl_alpha
atl[0] = tss[0] * atl_alpha

for i in range(1, n_days):
    ctl[i] = (1 - ctl_alpha) * ctl[i - 1] + ctl_alpha * tss[i]
    atl[i] = (1 - atl_alpha) * atl[i - 1] + atl_alpha * tss[i]

# TSB = previous-day CTL minus previous-day ATL
tsb = np.zeros(n_days)
tsb[1:] = ctl[:-1] - atl[:-1]

df = pd.DataFrame({DATE: dates, TSS: tss, CTL: ctl, ATL: atl, TSB: tsb})

# Plot: reads only df and the constants above
FRESH, TIRED, ZERO = "tsb_fresh", "tsb_tired", "zero"
df[FRESH] = df[TSB].clip(lower=0)
df[TIRED] = df[TSB].clip(upper=0)
df[ZERO] = 0.0

# Title — length-scaled font (baseline 50pt for ~67 chars)
title = "Cycling Season PMC · line-training-load-pmc · python · bokeh · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_size = f"{max(34, round(50 * ratio))}pt"

# Figure: primary y for CTL/ATL/TSS, secondary y for TSB
p = figure(
    width=3200,
    height=1800,
    x_axis_type="datetime",
    y_range=Range1d(start=0, end=df[[TSS, CTL, ATL]].max().max() * 1.1),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=210,
)

# Secondary y-axis for TSB (right side)
tsb_limit = df[TSB].abs().max() * 1.35
p.extra_y_ranges = {"tsb": Range1d(start=-tsb_limit, end=tsb_limit)}
tsb_axis = LinearAxis(
    y_range_name="tsb",
    axis_label=TSB,
    axis_label_text_font_size="42pt",
    axis_label_text_color=INK,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    axis_line_color=None,
    major_tick_line_color=INK_SOFT,
    minor_tick_line_color=None,
)
p.add_layout(tsb_axis, "right")

# ColumnDataSource
source = ColumnDataSource(df)

# Draw order: TSB areas → zero reference → TSS bars → CTL line → ATL line
# TSB positive area (fresh / green) — first series, always Imprint position 1
p.varea(
    x=DATE,
    y1=ZERO,
    y2=FRESH,
    source=source,
    y_range_name="tsb",
    fill_color=TSB_FRESH,
    fill_alpha=0.35,
    legend_label="Form TSB+ (Fresh)",
)

# TSB negative area (fatigued / red)
p.varea(
    x=DATE,
    y1=TIRED,
    y2=ZERO,
    source=source,
    y_range_name="tsb",
    fill_color=TSB_TIRED,
    fill_alpha=0.35,
    legend_label="Form TSB− (Tired)",
)

# TSB = 0 reference line (no legend entry — structural chrome)
p.line(x=DATE, y=ZERO, source=source, y_range_name="tsb", line_color=INK_SOFT, line_width=1.5, line_dash="dashed")

# Daily TSS bars — subordinate raw input
p.vbar(
    x=DATE,
    top=TSS,
    bottom=0,
    width=DAY_MS * 0.60,
    source=source,
    fill_color=INK_MUTED,
    fill_alpha=0.28,
    line_color=None,
    legend_label=TSS,
)

# CTL line — fitness / chronic load
p.line(x=DATE, y=CTL, source=source, line_color=CTL_COLOR, line_width=5.0, legend_label=CTL)

# ATL line — fatigue / acute load
p.line(x=DATE, y=ATL, source=source, line_color=ATL_COLOR, line_width=5.0, legend_label=ATL)

# Taper region annotation — final 21 days where load was progressively reduced
# Draws attention to the race-preparation narrative (DE-03 storytelling)
taper_start_ms = float(df[DATE].iloc[-min(TAPER_DAYS, len(df))].value) / 1_000_000  # ns → ms (bokeh datetime axis unit)
taper_end_ms = float(df[DATE].iloc[-1].value) / 1_000_000 + DAY_MS  # include last day
taper_box = BoxAnnotation(
    left=taper_start_ms, right=taper_end_ms, fill_color=INK_MUTED, fill_alpha=0.07, line_color=None
)
p.add_layout(taper_box)
taper_label = Label(
    x=taper_start_ms,
    y=p.y_range.end * 0.92,
    text="  Taper",
    text_color=INK_SOFT,
    text_font_size="28pt",
    text_alpha=0.65,
    x_units="data",
    y_units="data",
)
p.add_layout(taper_label)

# Theme chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text = title
p.title.text_font_size = title_size
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label = DATE
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None

p.yaxis[0].axis_label = "Load (CTL / ATL / TSS)"
p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Legend
p.legend.location = "top_left"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = None
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_width = 50
p.legend.glyph_height = 50
p.legend.spacing = 10
p.legend.padding = 16
p.legend.click_policy = "hide"

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Selenium (Bokeh export_png not available in CI)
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
# CDP override forces an exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the browser page in the page colour so the canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
