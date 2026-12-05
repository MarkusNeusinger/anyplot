""" anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import base64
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
    CustomJSTickFormatter,
    HoverTool,
    Label,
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
MODEL_BAND = 0.0008  # half-width of the shaded band around the model, in normalized flux

# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux error"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: simulated exoplanet transit (hot Jupiter style) observed over one orbit; replace this block with
# your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 600
period = 3.5  # orbital period in days
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))

transit_center = 0.5
transit_depth = 0.012  # ~1.2% flux dip
half_duration = 0.06

dist = np.abs(phase - transit_center)
in_transit = dist < half_duration
model_flux = np.ones(n_points)
model_flux[in_transit] = 1.0 - transit_depth * (0.5 + 0.5 * np.cos(np.pi * dist[in_transit] / half_duration))

flux_err = np.random.uniform(0.001, 0.002, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
df = pd.DataFrame({TIME: phase * period, PERIOD: period, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot: reads only df and the constants above
# Fold the observation times to orbital phase and order the rows by it, so the model draws as one curve
period_days = df[PERIOD].to_numpy(dtype=float)
folded = pd.DataFrame(
    {
        "phase": (df[TIME].to_numpy(dtype=float) % period_days) / period_days,
        "flux": df[FLUX].to_numpy(dtype=float),
        "flux_err": df[FLUX_ERR].to_numpy(dtype=float),
        "model": df[MODEL_FLUX].to_numpy(dtype=float),
    }
).sort_values("phase", kind="stable")
obs_phase = folded["phase"].to_numpy()
obs_flux = folded["flux"].to_numpy()
obs_err = folded["flux_err"].to_numpy()
model = folded["model"].to_numpy()

source_data = ColumnDataSource(
    data={
        "phase": obs_phase,
        "flux": obs_flux,
        "flux_err": obs_err,
        "upper": obs_flux + obs_err,
        "lower": obs_flux - obs_err,
    }
)
source_model = ColumnDataSource(
    data={"phase": obs_phase, "model": model, "upper": model + MODEL_BAND, "lower": model - MODEL_BAND}
)

y_min = min(np.nanmin(obs_flux), np.nanmin(model)) - 0.003
y_max = max(np.nanmax(obs_flux), np.nanmax(model)) + 0.003

# The model's out-of-transit level is the baseline; the transit spans the phases where the model dips below it
baseline_flux = np.nanmax(model)
dipping = model < baseline_flux
has_transit = bool(dipping.any())
dip_depth = baseline_flux - np.nanmin(model)

title = "lightcurve-transit · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label="Orbital Phase",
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

# Transit window highlight (subtle shaded box), drawn only when the model dips
if has_transit:
    transit_left = float(obs_phase[dipping].min())
    transit_right = float(obs_phase[dipping].max())
    transit_box = BoxAnnotation(left=transit_left, right=transit_right, fill_color=BRAND, fill_alpha=0.06)
    p.add_layout(transit_box)

# Baseline reference at the model's out-of-transit flux
baseline = Span(
    location=baseline_flux, dimension="width", line_color=INK_SOFT, line_width=2, line_dash=[8, 6], line_alpha=0.4
)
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
    base="phase", upper="upper", lower="lower", source=source_data, line_color=BRAND, line_alpha=0.3, line_width=1
)
whisker.upper_head.size = 0
whisker.lower_head.size = 0
p.add_layout(whisker)

# Data scatter — photometric measurements
scatter_r = p.scatter(
    x="phase",
    y="flux",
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
    x="phase",
    y="model",
    source=source_model,
    line_color=MODEL_COLOR,
    line_width=4,
    line_alpha=0.9,
    legend_label="Transit Model",
)

# Transit depth annotation — vertical line + label quantifying the dip, just right of the transit window
if has_transit:
    p.line(
        x=[transit_right + 0.018] * 2,
        y=[baseline_flux, baseline_flux - dip_depth],
        line_color=MODEL_COLOR,
        line_width=3,
        line_alpha=0.7,
    )
    p.scatter(
        x=[transit_right + 0.018] * 2,
        y=[baseline_flux, baseline_flux - dip_depth],
        size=10,
        color=MODEL_COLOR,
        marker="diamond",
        alpha=0.8,
    )
    depth_label = Label(
        x=transit_right + 0.025,
        y=baseline_flux - dip_depth / 2,
        text=f"Transit depth\n{dip_depth / baseline_flux * 100:.1f}%",
        text_font_size="30pt",
        text_color=INK,
        text_font_style="italic",
        text_align="left",
    )
    p.add_layout(depth_label)

# HoverTool for interactive exploration
hover = HoverTool(
    renderers=[scatter_r],
    tooltips=[("Phase", "@phase{0.0000}"), ("Flux", "@flux{0.00000}"), ("Error", "±@flux_err{0.00000}")],
    mode="mouse",
)
p.add_tools(hover)

# 4-decimal y-axis formatter for scientific precision
p.yaxis.formatter = CustomJSTickFormatter(code="return tick.toFixed(4);")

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
time.sleep(3)
# CDP screenshot at exact canvas dimensions — avoids viewport-height caps in headless Chrome
result = driver.execute_cdp_cmd(
    "Page.captureScreenshot", {"format": "png", "clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}}
)
with open(f"plot-{THEME}.png", "wb") as fh:
    fh.write(base64.b64decode(result["data"]))
driver.quit()
