"""anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled cells (fields stops of the style guide, per theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
BINS = 25  # bins per axis, coarse enough that the dense core reads as a gradient

# Columns: set these to your table's column names
TECH = "Tech stock return (%)"  # role: x
COMMODITY = "Commodity return (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("returns.csv")
np.random.seed(42)
# Two market regimes: a calm one with mild co-movement and a stress one where commodities rally as tech falls
calm = np.random.multivariate_normal([0.6, 0.3], [[0.7, 0.3], [0.3, 0.5]], 3600)
stress = np.random.multivariate_normal([-1.2, 2.2], [[0.8, -0.4], [-0.4, 0.6]], 1400)
sample = np.vstack([calm, stress])
df = pd.DataFrame({TECH: sample[:, 0], COMMODITY: sample[:, 1]})

# Plot: reads only df and the constants above
hist, x_edges, y_edges = np.histogram2d(df[TECH].dropna(), df[COMMODITY].dropna(), bins=BINS)

p = figure(
    width=3200,
    height=1800,
    title="histogram-2d · python · bokeh · anyplot.ai",
    x_axis_label=TECH,
    y_axis_label=COMMODITY,
    x_range=(x_edges[0], x_edges[-1]),
    y_range=(y_edges[0], y_edges[-1]),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
    tools="",
)

# Empty bins stay blank (NaN) so the lowest counts read against the page
counts = np.where(hist > 0, hist, np.nan)
color_mapper = LinearColorMapper(palette=IMPRINT_SEQ, low=1, high=np.nanmax(counts), nan_color="rgba(0,0,0,0)")
p.image(
    image=[counts.T],
    x=x_edges[0],
    y=y_edges[0],
    dw=x_edges[-1] - x_edges[0],
    dh=y_edges[-1] - y_edges[0],
    color_mapper=color_mapper,
)
# Hover answers only on occupied bins: a transparent quad layer carries their counts, the image has no tooltip
col, row = np.nonzero(hist)
hover_source = ColumnDataSource(
    {
        "left": x_edges[col],
        "right": x_edges[col + 1],
        "bottom": y_edges[row],
        "top": y_edges[row + 1],
        "count": hist[col, row].astype(int),
    }
)
hover_layer = p.quad(
    left="left",
    right="right",
    bottom="bottom",
    top="top",
    source=hover_source,
    fill_alpha=0,
    line_alpha=0,
    hover_fill_alpha=0,
    hover_line_alpha=0,
)
p.add_tools(HoverTool(renderers=[hover_layer], tooltips=[("Count", "@count")]))

color_bar = ColorBar(
    color_mapper=color_mapper,
    width=60,
    location=(0, 0),
    title="Count per bin",
    title_text_font_size="38pt",
    title_text_color=INK,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    title_standoff=20,
    background_fill_color=PAGE_BG,
    major_tick_line_color=INK_SOFT,
    bar_line_color=INK_SOFT,
)
p.add_layout(color_bar, "right")

# Style
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_alpha = 0.0
p.ygrid.grid_line_alpha = 0.0

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
