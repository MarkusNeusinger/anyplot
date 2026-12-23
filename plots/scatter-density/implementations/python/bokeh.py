""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, HoverTool, LinearColorMapper
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks: points sit on the page, so the sparse end keeps 3:1
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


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


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
BUOY_SST = "Buoy-measured SST (°C)"  # role: x
SATELLITE_SST = "Satellite-retrieved SST (°C)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("sst_matchups.csv")
np.random.seed(42)
n_tropical, n_midlat, n_cloudy = 1900, 1800, 300
buoy = np.concatenate(
    [
        np.random.normal(28.2, 0.9, n_tropical),  # warm-pool moorings
        np.random.uniform(8.0, 24.0, n_midlat),  # drifters across the mid-latitudes
        np.random.uniform(10.0, 29.0, n_cloudy),  # matchups with undetected cloud
    ]
)
retrieval_error = np.concatenate(
    [
        np.random.normal(0.0, 0.35, n_tropical + n_midlat),
        -np.random.gamma(2.0, 1.1, n_cloudy),  # cloud contamination biases retrievals cold
    ]
)
df = pd.DataFrame({BUOY_SST: buoy.round(2), SATELLITE_SST: (buoy + retrieval_error).round(2)})

# Plot: reads only df and the constants above
points = df.dropna(subset=[BUOY_SST, SATELLITE_SST]).copy()
xy = points[[BUOY_SST, SATELLITE_SST]].to_numpy(dtype=float).T
points["density"] = gaussian_kde(xy)(xy)
points = points.sort_values("density")  # sparse first, so dense points sit on top

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=points["density"].min(), high=points["density"].max())
lo = min(points[BUOY_SST].min(), points[SATELLITE_SST].min())
hi = max(points[BUOY_SST].max(), points[SATELLITE_SST].max())

title = "Satellite vs Buoy Sea Surface Temperature · scatter-density · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

p = figure(
    width=2400,
    height=2400,
    title=title,
    x_axis_label=BUOY_SST,
    y_axis_label=SATELLITE_SST,
    toolbar_location=None,
    match_aspect=True,
    aspect_scale=1,
    min_border_bottom=170,
    min_border_left=190,
    min_border_top=120,
    min_border_right=60,
)

p.line(
    [lo, hi],
    [lo, hi],
    line_color=INK_MUTED,
    line_width=4,
    line_dash="dashed",
    legend_label="1:1 line (perfect agreement)",
)
dots = p.scatter(
    x=BUOY_SST,
    y=SATELLITE_SST,
    source=ColumnDataSource(points),
    size=11,
    fill_color={"field": "density", "transform": color_mapper},
    line_color=None,
    fill_alpha=1.0,
)
p.add_tools(
    HoverTool(
        renderers=[dots],
        tooltips=[
            (BUOY_SST, f"@{{{BUOY_SST}}}{{0.00}}"),
            (SATELLITE_SST, f"@{{{SATELLITE_SST}}}{{0.00}}"),
            ("Density", "@density{0.0000}"),
        ],
    )
)

color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=BasicTicker(desired_num_ticks=6),
    title="Point density (2-D KDE)",
    title_text_font_size="34pt",
    title_text_color=INK,
    title_text_font_style="normal",
    title_standoff=24,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    bar_line_color=None,
    width=50,
    padding=30,
    label_standoff=16,
)
p.add_layout(color_bar, "right")

# Style
p.title.text_font_size = title_size
p.title.text_color = INK
p.title.text_font_style = "normal"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.9
p.legend.border_line_color = INK_SOFT
p.legend.glyph_height = 40
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.padding = 20
p.legend.margin = 30

# Save: interactive HTML, then a headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title="scatter-density · bokeh · anyplot.ai")
save(p)

W, H = 2400, 2400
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
