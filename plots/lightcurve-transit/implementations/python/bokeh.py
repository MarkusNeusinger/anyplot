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
from bokeh.models import (
    Band,
    BoxAnnotation,
    ColumnDataSource,
    HoverTool,
    Label,
    NumeralTickFormatter,
    Range1d,
    Span,
    Whisker,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order, theme-independent
BRAND = "#009E73"  # position 1 — always first series (photometric data)
MODEL_COLOR = "#C475FD"  # position 2 — transit model curve

# Constants
BASELINE = 1.0  # normalized out-of-transit flux

# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux
PHASE = "Orbital Phase"  # role: extra
UPPER = "Flux + error"  # role: extra
LOWER = "Flux - error"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 600
orbital_period = 3.5
phase_sim = np.sort(np.random.uniform(0.0, 1.0, n_points))
dist = np.abs(phase_sim - 0.5)
model_sim = np.ones(n_points)
in_sim = dist < 0.06
model_sim[in_sim] = 1.0 - 0.012 * (0.5 + 0.5 * np.cos(np.pi * dist[in_sim] / 0.06))
err_sim = np.random.uniform(0.001, 0.002, n_points)
df = pd.DataFrame(
    {
        TIME: phase_sim * orbital_period,
        PERIOD: orbital_period,
        FLUX: model_sim + np.random.normal(0, 1, n_points) * err_sim,
        FLUX_ERR: err_sim,
        MODEL_FLUX: model_sim,
    }
)

# Plot: reads only df and the constants above
df[PHASE] = (df[TIME] % df[PERIOD]) / df[PERIOD]
df[UPPER] = df[FLUX] + df[FLUX_ERR]
df[LOWER] = df[FLUX] - df[FLUX_ERR]
df = df.sort_values(PHASE)

# Transit geometry, derived from the model column
in_transit = df[MODEL_FLUX] < BASELINE
transit_lo, transit_hi = df.loc[in_transit, PHASE].agg(["min", "max"])
transit_center = (transit_lo + transit_hi) / 2
half_duration = (transit_hi - transit_lo) / 2
transit_depth = BASELINE - df[MODEL_FLUX].min()

# Smooth model curve and its confidence band
smooth = pd.DataFrame({PHASE: np.linspace(0.0, 1.0, 3000)})
smooth[MODEL_FLUX] = np.interp(smooth[PHASE], df[PHASE], df[MODEL_FLUX])
band_half = 0.5 * df[FLUX_ERR].median()
smooth[UPPER] = smooth[MODEL_FLUX] + band_half
smooth[LOWER] = smooth[MODEL_FLUX] - band_half

source_data = ColumnDataSource(df)
source_model = ColumnDataSource(smooth)

pad = 0.003
y_min = min(df[FLUX].min(), df[MODEL_FLUX].min()) - pad
y_max = max(df[FLUX].max(), df[MODEL_FLUX].max()) + pad

title = "lightcurve-transit · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PHASE,
    y_axis_label=FLUX,
    x_range=Range1d(-0.02, 1.02),
    y_range=Range1d(y_min, y_max),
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

# Transit window highlight (subtle shaded box)
transit_box = BoxAnnotation(
    left=transit_center - half_duration, right=transit_center + half_duration, fill_color=BRAND, fill_alpha=0.06
)
p.add_layout(transit_box)

# Baseline reference at flux = 1.0
baseline = Span(
    location=BASELINE, dimension="width", line_color=INK_SOFT, line_width=2, line_dash=[8, 6], line_alpha=0.4
)
p.add_layout(baseline)

# Confidence band around transit model
band = Band(
    base=PHASE, upper=UPPER, lower=LOWER, source=source_model, fill_color=MODEL_COLOR, fill_alpha=0.12, line_color=None
)
p.add_layout(band)

# Error bars — increased alpha for visibility
whisker = Whisker(
    base=PHASE, upper=UPPER, lower=LOWER, source=source_data, line_color=BRAND, line_alpha=0.2, line_width=1
)
whisker.upper_head.size = 0
whisker.lower_head.size = 0
p.add_layout(whisker)

# Data scatter — photometric measurements
scatter_r = p.scatter(
    x=PHASE,
    y=FLUX,
    source=source_data,
    size=8,
    color=BRAND,
    alpha=0.45,
    line_color=PAGE_BG,
    line_width=0.5,
    legend_label="Photometric Data",
)

# Transit model curve
p.line(
    x=PHASE,
    y=MODEL_FLUX,
    source=source_model,
    line_color=MODEL_COLOR,
    line_width=4,
    line_alpha=0.9,
    legend_label="Transit Model",
)

# Transit depth annotation — vertical line + label quantifying the dip
p.line(
    x=[transit_center + half_duration + 0.018] * 2,
    y=[BASELINE, BASELINE - transit_depth],
    line_color=MODEL_COLOR,
    line_width=3,
    line_alpha=0.7,
)
p.scatter(
    x=[transit_center + half_duration + 0.018] * 2,
    y=[BASELINE, BASELINE - transit_depth],
    size=10,
    color=MODEL_COLOR,
    marker="diamond",
    alpha=0.8,
)
depth_label = Label(
    x=transit_center + half_duration + 0.025,
    y=BASELINE - transit_depth / 2,
    text=f"Transit depth\n{transit_depth * 100:.1f}%",
    text_font_size="30pt",
    text_color=INK,
    text_font_style="italic",
    text_align="left",
)
p.add_layout(depth_label)

# HoverTool for interactive exploration
hover = HoverTool(
    renderers=[scatter_r],
    tooltips=[
        ("Phase", f"@{{{PHASE}}}{{0.0000}}"),
        ("Flux", f"@{{{FLUX}}}{{0.00000}}"),
        ("Error", f"±@{{{FLUX_ERR}}}{{0.00000}}"),
    ],
    mode="mouse",
)
p.add_tools(hover)

# 4-decimal y-axis formatter for scientific precision
p.yaxis.formatter = NumeralTickFormatter(format="0.0000")

# Typography — standard 3200×1800 sizes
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

# Axis lines and ticks
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid — y-axis only, very subtle
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Legend
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = None
p.legend.padding = 20
p.legend.spacing = 10
p.legend.glyph_height = 50
p.legend.glyph_width = 50

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium — export_png is not available in CI)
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
# Pin the viewport exactly: headless Chrome reserves a phantom title bar that shortens innerHeight
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
