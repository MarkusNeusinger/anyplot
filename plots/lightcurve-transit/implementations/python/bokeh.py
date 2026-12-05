"""anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, NumeralTickFormatter, Range1d, Span, Whisker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Orbital Phase"  # role: time
PERIOD = "Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux Error"  # role: flux_err
MODEL_FLUX = "Model Flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("transit.csv")
np.random.seed(42)
n_points = 800
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
dist = np.abs(phase - 0.5)
model = np.where(dist < 0.06, 1.0 - 0.012 * (0.5 + 0.5 * np.cos(np.pi * dist / 0.06)), 1.0)
flux_err = np.random.uniform(0.001, 0.002, n_points)
df = pd.DataFrame(
    {TIME: phase, FLUX: model + np.random.normal(0, 1, n_points) * flux_err, FLUX_ERR: flux_err, MODEL_FLUX: model}
)

# Plot: reads only df and the constants above
UPPER, LOWER = "upper", "lower"
df = df.sort_values(TIME).reset_index(drop=True)
df[UPPER] = df[FLUX] + df[FLUX_ERR]
df[LOWER] = df[FLUX] - df[FLUX_ERR]
source = ColumnDataSource(df)

baseline = df[MODEL_FLUX].max()
in_transit = df[df[MODEL_FLUX] < baseline]
depth = baseline - df[MODEL_FLUX].min()
transit_right = in_transit[TIME].max()
pad = 0.003
y_low, y_high = df[LOWER].min() - pad, df[UPPER].max() + pad
x_pad = 0.02 * (df[TIME].max() - df[TIME].min())

title = "lightcurve-transit · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=TIME,
    y_axis_label=FLUX,
    x_range=Range1d(df[TIME].min() - x_pad, df[TIME].max() + x_pad),
    y_range=Range1d(y_low, y_high),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Theme chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Baseline reference at the out-of-transit level
p.add_layout(
    Span(location=baseline, dimension="width", line_color=INK_SOFT, line_width=2, line_dash=[8, 6], line_alpha=0.5)
)

# Error bars
whisker = Whisker(
    base=TIME, upper=UPPER, lower=LOWER, source=source, line_color=IMPRINT_PALETTE[0], line_alpha=0.45, line_width=1.5
)
whisker.upper_head.size = 0
whisker.lower_head.size = 0
p.add_layout(whisker)

# Photometric measurements
scatter_r = p.scatter(
    x=TIME,
    y=FLUX,
    source=source,
    size=10,
    color=IMPRINT_PALETTE[0],
    alpha=0.85,
    line_color=PAGE_BG,
    line_width=0.5,
    legend_label="Photometric Data",
)

# Transit model curve: the model_flux column
p.line(
    x=TIME,
    y=MODEL_FLUX,
    source=source,
    line_color=IMPRINT_PALETTE[1],
    line_width=5,
    line_alpha=0.95,
    legend_label="Transit Model",
)

# Transit depth bracket + label, measured from the model column
bracket_x = [transit_right + 0.018] * 2
bracket_y = [baseline, baseline - depth]
p.line(x=bracket_x, y=bracket_y, line_color=IMPRINT_PALETTE[1], line_width=3, line_alpha=0.8)
p.scatter(x=bracket_x, y=bracket_y, size=12, color=IMPRINT_PALETTE[1], marker="diamond", alpha=0.9)
p.add_layout(
    Label(
        x=transit_right + 0.027,
        y=baseline - depth / 2,
        text=f"Transit depth\n{depth * 100:.1f}%",
        text_font_size="30pt",
        text_color=INK,
        text_font_style="italic",
        text_align="left",
    )
)

# Hover for the interactive HTML
p.add_tools(
    HoverTool(
        renderers=[scatter_r],
        tooltips=[
            ("Phase", f"@{{{TIME}}}{{0.0000}}"),
            ("Flux", f"@{{{FLUX}}}{{0.00000}}"),
            ("Error", f"±@{{{FLUX_ERR}}}{{0.00000}}"),
        ],
    )
)
p.yaxis.formatter = NumeralTickFormatter(format="0.0000")

# Typography
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_standoff = 20
p.yaxis.axis_label_standoff = 20
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Axis lines, ticks, grid
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Legend
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.padding = 20
p.legend.spacing = 12
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (export_png is not available in CI)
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
# Pin the viewport: the outer window reserves a phantom title bar, so innerHeight is short of H
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
