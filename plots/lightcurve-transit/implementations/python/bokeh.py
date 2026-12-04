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

# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL = "Model flux"  # role: model_flux
PHASE = "Orbital Phase"  # derived below: time folded on the period

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 600
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))
dist = np.abs(phase - 0.5)
model_flux = np.ones(n_points)
in_transit = dist < 0.06
model_flux[in_transit] = 1.0 - 0.012 * (0.5 + 0.5 * np.cos(np.pi * dist[in_transit] / 0.06))
flux_err = np.random.uniform(0.001, 0.002, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
orbital_period = 3.5
df = pd.DataFrame(
    {TIME: phase * orbital_period, PERIOD: orbital_period, FLUX: flux, FLUX_ERR: flux_err, MODEL: model_flux}
)

# Plot: reads only df and the constants above
df[PHASE] = (df[TIME] % df[PERIOD]) / df[PERIOD]
df["upper"] = df[FLUX] + df[FLUX_ERR]
df["lower"] = df[FLUX] - df[FLUX_ERR]

# Transit parameters recovered from the model column, then the smooth model curve on a dense grid
transit_depth = 1.0 - df[MODEL].min()
dipped = df.loc[df[MODEL] < 1.0, PHASE]
transit_center = (dipped.min() + dipped.max()) / 2
half_duration = (dipped.max() - dipped.min()) / 2 * 1.04
phase_model = np.linspace(df[PHASE].min(), df[PHASE].max(), 3000)
dist_m = np.abs(phase_model - transit_center)
model_smooth = np.ones(len(phase_model))
dip = dist_m < half_duration
model_smooth[dip] = 1.0 - transit_depth * (0.5 + 0.5 * np.cos(np.pi * dist_m[dip] / half_duration))
band_half = 0.0008

source_data = ColumnDataSource(df)
source_model = ColumnDataSource(
    data={
        "phase": phase_model,
        "model": model_smooth,
        "upper": model_smooth + band_half,
        "lower": model_smooth - band_half,
    }
)

pad = 0.003
y_min = min(df[FLUX].min(), model_smooth.min()) - pad
y_max = max(df[FLUX].max(), model_smooth.max()) + pad

title = "lightcurve-transit · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PHASE,
    y_axis_label=FLUX,
    x_range=Range1d(df[PHASE].min() - 0.02, df[PHASE].max() + 0.02),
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
baseline = Span(location=1.0, dimension="width", line_color=INK_SOFT, line_width=2, line_dash=[8, 6], line_alpha=0.4)
p.add_layout(baseline)

# Confidence band around transit model
band = Band(
    base="phase",
    upper="upper",
    lower="lower",
    source=source_model,
    fill_color=MODEL_COLOR,
    fill_alpha=0.12,
    line_color=None,
)
p.add_layout(band)

# Error bars — increased alpha for visibility
whisker = Whisker(
    base=PHASE, upper="upper", lower="lower", source=source_data, line_color=BRAND, line_alpha=0.3, line_width=1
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
    alpha=0.65,
    line_color=PAGE_BG,
    line_width=0.5,
    legend_label="Photometric Data",
)

# Transit model curve
p.line(
    x="phase",
    y="model",
    source=source_model,
    line_color=MODEL_COLOR,
    line_width=4,
    line_alpha=0.9,
    legend_label="Transit Model",
)

# Transit depth annotation — vertical line + label quantifying the dip
p.line(
    x=[transit_center + half_duration + 0.018] * 2,
    y=[1.0, 1.0 - transit_depth],
    line_color=MODEL_COLOR,
    line_width=3,
    line_alpha=0.7,
)
p.scatter(
    x=[transit_center + half_duration + 0.018] * 2,
    y=[1.0, 1.0 - transit_depth],
    size=10,
    color=MODEL_COLOR,
    marker="diamond",
    alpha=0.8,
)
depth_label = Label(
    x=transit_center + half_duration + 0.025,
    y=1.0 - transit_depth / 2,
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
        (PHASE, f"@{{{PHASE}}}{{0.0000}}"),
        (FLUX, f"@{{{FLUX}}}{{0.00000}}"),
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
p.legend.border_line_color = INK_SOFT
p.legend.padding = 20
p.legend.spacing = 10
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16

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
# Pin the viewport (headless Chrome reserves a phantom title bar) and paint the page in the theme color
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
