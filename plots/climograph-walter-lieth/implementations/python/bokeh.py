""" anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-01
"""

import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import FixedTicker, Label, LinearAxis, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TEMP_COLOR = IMPRINT_PALETTE[4]  # semantic: red for heat
PRECIP_COLOR = IMPRINT_PALETTE[2]  # semantic: blue for water

# Constants
MM_PER_DEG = 2.0  # Walter-Lieth scaling: 10 °C line up with 20 mm
TEMP_STEP = 10  # tick spacing of the temperature axis (°C)

# Columns: set these to your table's column names
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIPITATION = "Precipitation (mm)"  # role: precipitation
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m)"  # role: elevation
PERIOD = "Normals period"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("climate_normals.csv")
# Mediterranean coastal station "Valora" (fictional), 1991-2020 normals
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        TEMPERATURE: [9.2, 10.1, 12.5, 15.3, 18.9, 23.5, 26.8, 27.1, 23.8, 18.5, 13.2, 10.0],
        PRECIPITATION: [62.0, 48.0, 41.0, 38.0, 26.0, 8.0, 3.0, 5.0, 28.0, 65.0, 72.0, 71.0],
        STATION: "Valora",
        ELEVATION: 85,
        PERIOD: "1991-2020",
    }
)

# Plot: reads only df and the constants above
months = df[MONTH].astype(str).tolist()
temperature = df[TEMPERATURE].to_numpy(dtype=float)
precipitation = df[PRECIPITATION].to_numpy(dtype=float)
x_idx = np.arange(len(df), dtype=float)
temp_equiv = precipitation / MM_PER_DEG  # precipitation mapped onto the temperature axis

# Fine interpolation so the fills switch exactly where the curves cross
x_fine = np.linspace(x_idx[0], x_idx[-1], 100 * len(df))
temp_fine = np.interp(x_fine, x_idx, temperature)
tequiv_fine = np.interp(x_fine, x_idx, temp_equiv)
humid_mask = tequiv_fine > temp_fine  # precipitation curve above the temperature line
arid_mask = temp_fine > tequiv_fine  # temperature line above the precipitation curve
y1_humid = np.where(humid_mask, tequiv_fine, temp_fine)
y1_arid = np.where(arid_mask, temp_fine, tequiv_fine)

# Axis ranges: left in °C, right at twice the scale; room below zero for labels and frost, above for the header
top_data = np.nanmax([np.nanmax(temperature), np.nanmax(temp_equiv)])
low_data = np.nanmin([np.nanmin(temperature), np.nanmin(temp_equiv), 0.0])
t_max = math.ceil(top_data * 1.12 / TEMP_STEP) * TEMP_STEP
t_min = math.floor((low_data - 5) / 5) * 5
left_ticks = list(np.arange(math.ceil(t_min / TEMP_STEP) * TEMP_STEP, t_max + 1, TEMP_STEP))
x_pad = 0.5


def run_center(mask):
    """Centre (in month units) of the longest stretch where mask is True, or None."""
    best, start = None, None
    for i, flag in enumerate([*mask, False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            if best is None or i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    return None if best is None else float(x_fine[best[0] : best[1]].mean())


station_header = (
    f"{df[STATION].iloc[0]}  ·  {df[ELEVATION].iloc[0]:.0f} m a.s.l.  ·  "
    f"T = {np.nanmean(temperature):.1f}°C  ·  "
    f"P = {np.nansum(precipitation):.0f} mm/yr  ·  {df[PERIOD].iloc[0]}"
)

# Title length scaling
title_str = "climograph-walter-lieth · python · bokeh · anyplot.ai"
ratio = 67 / len(title_str) if len(title_str) > 67 else 1.0
title_size = f"{max(34, round(50 * ratio))}pt"

p = figure(
    width=3200,
    height=1800,
    x_range=Range1d(x_idx[0] - x_pad, x_idx[-1] + x_pad),
    y_range=Range1d(t_min, t_max),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=230,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Right axis: precipitation at 2x the temperature scale, ticks aligned with the left ones
p.extra_y_ranges = {"precip": Range1d(t_min * MM_PER_DEG, t_max * MM_PER_DEG)}
right_ax = LinearAxis(
    y_range_name="precip",
    axis_label=PRECIPITATION,
    ticker=FixedTicker(ticks=[t * MM_PER_DEG for t in left_ticks]),
    axis_label_text_font_size="42pt",
    axis_label_text_color=PRECIP_COLOR,
    major_label_text_font_size="34pt",
    major_label_text_color=PRECIP_COLOR,
    axis_line_color=PRECIP_COLOR,
    major_tick_line_color=PRECIP_COLOR,
    minor_tick_line_color=PRECIP_COLOR,
)
p.add_layout(right_ax, "right")

# Fills: stronger alpha on the dark page to keep them visible
humid_alpha = 0.32 if THEME == "dark" else 0.20
arid_alpha = 0.38 if THEME == "dark" else 0.20
p.varea(x=x_fine, y1=y1_humid, y2=temp_fine, fill_color=PRECIP_COLOR, fill_alpha=humid_alpha)
p.varea(x=x_fine, y1=y1_arid, y2=tequiv_fine, fill_color=TEMP_COLOR, fill_alpha=arid_alpha)

# Curves (precipitation drawn in temperature-scale units on the left axis)
p.line(x=x_idx, y=temp_equiv, line_color=PRECIP_COLOR, line_width=5, legend_label=PRECIPITATION)
p.line(x=x_idx, y=temperature, line_color=TEMP_COLOR, line_width=5, legend_label=TEMPERATURE)
p.scatter(x=x_idx, y=temperature, fill_color=TEMP_COLOR, line_color=PAGE_BG, size=16)
p.scatter(x=x_idx, y=temp_equiv, fill_color=PRECIP_COLOR, line_color=PAGE_BG, size=16)

# Zero-degree reference line
p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=2, line_dash="dashed"))

# Frost indicator: blocks below the baseline for months with a mean below 0 °C
for x, t in zip(x_idx, temperature, strict=True):
    if t < 0:
        p.varea(x=[x - 0.45, x + 0.45], y1=[t_min, t_min], y2=[0.0, 0.0], fill_color=PRECIP_COLOR, fill_alpha=0.45)

# Title
p.title.text = title_str
p.title.text_font_size = title_size
p.title.text_color = INK
p.title.text_font_style = "bold"

# Station header at the top left of the plot
p.add_layout(
    Label(
        x=x_idx[0] + 0.1,
        y=t_max - 3,
        text=station_header,
        text_font_size="32pt",
        text_color=INK,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.90,
        border_line_color=INK_SOFT,
        border_line_alpha=0.50,
        padding=12,
    )
)

# Period labels at the centre of the longest humid and arid stretches
for mask, text, color in ((humid_mask, "humid", PRECIP_COLOR), (arid_mask, "arid", TEMP_COLOR)):
    center = run_center(mask)
    if center is not None:
        p.add_layout(
            Label(
                x=center,
                y=t_min + 1.5,
                text=text,
                text_font_size="30pt",
                text_color=color,
                text_alpha=0.70,
                text_font_style="italic",
                text_align="center",
            )
        )

# Left axis (temperature, red like its line)
left_ax = p.yaxis[0]
left_ax.axis_label = TEMPERATURE
left_ax.axis_label_text_font_size = "42pt"
left_ax.axis_label_text_color = TEMP_COLOR
left_ax.major_label_text_font_size = "34pt"
left_ax.major_label_text_color = TEMP_COLOR
left_ax.axis_line_color = TEMP_COLOR
left_ax.major_tick_line_color = TEMP_COLOR
left_ax.minor_tick_line_color = TEMP_COLOR
left_ax.ticker = FixedTicker(ticks=left_ticks)

# X axis (months)
p.xaxis.axis_label = MONTH
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = INK_SOFT
p.xaxis.ticker = FixedTicker(ticks=list(x_idx))
p.xaxis.major_label_overrides = dict(enumerate(months))

# Grid
for grid in (p.xgrid, p.ygrid):
    grid.grid_line_color = INK
    grid.grid_line_alpha = 0.10
    grid.grid_line_width = 1

# Legend
p.legend.location = "top_right"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.padding = 20
p.legend.spacing = 14

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome at the exact canvas size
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
