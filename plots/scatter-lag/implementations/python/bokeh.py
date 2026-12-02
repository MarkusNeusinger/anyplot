"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py which shadows the installed
# bokeh package when its directory is at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from bokeh.transform import linear_cmap
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (single polarity), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants
LAG = 1  # lag order k: plot y(t) against y(t + k); keep LATER's label in step with it

# Columns: set these to your table's column names
EARLIER = "Series y(t)"  # role: value
LATER = "Series y(t + 1)"  # role: lag
TIME_STEP = "Time step"  # role: extra

# Data: replace this block with your own table, one row per (y(t), y(t + lag)) pair
np.random.seed(42)
n_obs = 500
phi = 0.85  # AR(1) coefficient: strong positive autocorrelation
noise = np.random.normal(0, 1, n_obs)
series = np.zeros(n_obs)
series[0] = noise[0]
for i in range(1, n_obs):
    series[i] = phi * series[i - 1] + noise[i]
df = pd.DataFrame({EARLIER: series[:-LAG], LATER: series[LAG:], TIME_STEP: np.arange(n_obs - LAG)})

# Plot
title = "scatter-lag · python · bokeh · anyplot.ai"

source = ColumnDataSource(df)
correlation = df[EARLIER].corr(df[LATER])
t_min, t_max = df[TIME_STEP].min(), df[TIME_STEP].max()

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=EARLIER,
    y_axis_label=LATER,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=200,
)

cmap = linear_cmap(TIME_STEP, palette=IMPRINT_SEQ256, low=t_min, high=t_max)

p.scatter(
    x=EARLIER, y=LATER, source=source, size=20, fill_color=cmap, line_color=PAGE_BG, line_width=0.8, fill_alpha=0.7
)

# Diagonal reference line (y = x)
axis_min = min(df[EARLIER].min(), df[LATER].min()) - 0.5
axis_max = max(df[EARLIER].max(), df[LATER].max()) + 0.5
p.x_range.start = p.y_range.start = axis_min
p.x_range.end = p.y_range.end = axis_max
p.line(
    [axis_min, axis_max], [axis_min, axis_max], line_color=INK_SOFT, line_dash="dashed", line_width=3, line_alpha=0.5
)

# Color bar for temporal progression
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=t_min, high=t_max)
color_bar = ColorBar(
    color_mapper=color_mapper,
    title=TIME_STEP,
    title_text_font_size="28pt",
    title_text_color=INK,
    title_standoff=20,
    major_label_text_font_size="24pt",
    major_label_text_color=INK_SOFT,
    label_standoff=12,
    width=60,
    padding=40,
    background_fill_color=PAGE_BG,
)
p.add_layout(color_bar, "right")

# Correlation annotation
corr_label = Label(
    x=axis_min + 0.03 * (axis_max - axis_min),
    y=axis_max - 0.08 * (axis_max - axis_min),
    text=f"r = {correlation:.3f}",
    text_font_size="32pt",
    text_color=INK,
    text_font_style="bold",
)
p.add_layout(corr_label)

# HoverTool — distinctive Bokeh interactive feature (active in HTML export)
hover = HoverTool(tooltips=[(EARLIER, f"@{{{EARLIER}}}"), (LATER, f"@{{{LATER}}}"), (TIME_STEP, f"@{{{TIME_STEP}}}")])
p.add_tools(hover)

# Style — canonical font sizes for 3200×1800 (see prompts/library/bokeh.md)
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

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

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML (interactive catalog artifact) then PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
WIN_H = H + 150  # browser viewport offset buffer
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{WIN_H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, WIN_H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
time.sleep(3)
driver.execute_script(
    "document.body.style.backgroundColor = arguments[0];document.documentElement.style.backgroundColor = arguments[0];",
    PAGE_BG,
)
time.sleep(1)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
