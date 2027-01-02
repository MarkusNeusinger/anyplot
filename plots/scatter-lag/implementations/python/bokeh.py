""" anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-02
"""

import math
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
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from bokeh.transform import linear_cmap
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (continuous time index), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


# Constants
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
VALUE = "Temperature anomaly (°C)"  # role: value
LAG = "Lag order"  # role: lag
HOUR = "Hour"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
# Hourly temperature anomaly from a strongly autocorrelated AR(1) process (phi = 0.85)
np.random.seed(42)
n_obs = 500
phi = 0.85
noise = np.random.normal(0, 1, n_obs)
series = np.zeros(n_obs)
series[0] = noise[0]
for i in range(1, n_obs):
    series[i] = phi * series[i - 1] + noise[i]
df = pd.DataFrame({HOUR: np.arange(n_obs), VALUE: series, LAG: 1})

# Plot: reads only df and the constants above
lag = int(df[LAG].iloc[0])  # lag order k: plots y(t) against y(t + k)
X_COL = VALUE
Y_COL = "later"  # short fixed column name for the value at t + lag
X_LABEL = f"{VALUE} at hour t"
Y_LABEL = f"{VALUE} at hour t + {lag}"
pairs = pd.DataFrame(
    {X_COL: df[VALUE].to_numpy()[:-lag], Y_COL: df[VALUE].to_numpy()[lag:], HOUR: df[HOUR].to_numpy()[:-lag]}
)
correlation = pairs[X_COL].corr(pairs[Y_COL])
source = ColumnDataSource(pairs)

p = figure(
    width=3200,
    height=1800,
    title="scatter-lag · python · bokeh · anyplot.ai",
    x_axis_label=X_LABEL,
    y_axis_label=Y_LABEL,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=200,
)

ramp = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
cmap = linear_cmap(HOUR, palette=ramp, low=pairs[HOUR].min(), high=pairs[HOUR].max())

points = p.scatter(
    x=X_COL, y=Y_COL, source=source, size=25, fill_color=cmap, line_color=PAGE_BG, line_width=0.8, fill_alpha=0.75
)

# Diagonal reference line (y = x), spanning the shared value range of both axes
axis_min = min(pairs[X_COL].min(), pairs[Y_COL].min()) - 0.5
axis_max = max(pairs[X_COL].max(), pairs[Y_COL].max()) + 0.5
p.line(
    [axis_min, axis_max], [axis_min, axis_max], line_color=INK_SOFT, line_dash="dashed", line_width=3, line_alpha=0.5
)

# Color bar shares the mapper of the points
color_bar = ColorBar(
    color_mapper=cmap["transform"],
    title=HOUR,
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

# Correlation annotation, placed in the empty upper-left corner
p.add_layout(
    Label(
        x=axis_min + 0.3,
        y=axis_max - 0.7,
        text=f"r = {correlation:.3f}",
        text_font_size="32pt",
        text_color=INK,
        text_font_style="bold",
    )
)

# HoverTool: active in the HTML export
p.add_tools(
    HoverTool(
        renderers=[points],
        tooltips=[(HOUR, f"@{{{HOUR}}}"), (X_LABEL, f"@{{{X_COL}}}{{0.00}}"), (Y_LABEL, f"@{{{Y_COL}}}{{0.00}}")],
    )
)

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
time.sleep(3)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(1)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
