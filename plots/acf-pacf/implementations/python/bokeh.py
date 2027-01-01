""" anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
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
from bokeh.layouts import column
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from statsmodels.tsa.stattools import acf, pacf


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # significant lags
AR_ACCENT = IMPRINT_PALETTE[3]  # structural AR lags (ochre)
CI_COLOR = IMPRINT_PALETTE[4]  # confidence bounds (red, semantic threshold)

# Constants
MAX_LAGS = 35  # default of the plot type: 30-40 lags
Z_95 = 1.96  # two-sided 95% bound, +/- Z_95 / sqrt(N)

# Columns: set this to your table's column name
VALUE = "Monthly sales (index)"  # role: value

# Data: replace this block with your own series, for example df = pd.read_csv("sales.csv")
# Simulated monthly retail sales with AR(2) structure: positive lag-1 momentum, negative lag-2 correction
np.random.seed(42)
n_obs = 200
series = np.zeros(n_obs)
for i in range(2, n_obs):
    series[i] = 0.6 * series[i - 1] - 0.3 * series[i - 2] + np.random.randn()
df = pd.DataFrame({VALUE: series})

# Plot: reads only df and the constants above
values = df[VALUE].dropna().to_numpy()
n_obs = len(values)
n_lags = min(MAX_LAGS, n_obs // 2 - 1)
acf_values = acf(values, nlags=n_lags, fft=True)
pacf_values = pacf(values, nlags=n_lags, method="ywm")
conf_bound = Z_95 / np.sqrt(n_obs)

# Canvas: two stacked subplots; Selenium screenshots the viewport at W x H = 3200 x 1800
W, H = 3200, 1800
SUBPLOT_H = 880

# ACF starts at lag 0 (always 1.0), PACF at lag 1
panels = [
    {"name": "ACF", "lags": np.arange(len(acf_values)), "vals": acf_values},
    {"name": "PACF", "lags": np.arange(1, len(pacf_values)), "vals": pacf_values[1:]},
]
borders = [(140, 110), (160, 50)]  # (bottom, top) per panel

figures = []
for panel, (border_bottom, border_top) in zip(panels, borders, strict=True):
    name, lags, vals = panel["name"], panel["lags"], panel["vals"]
    significant = np.abs(vals) > conf_bound
    colors = [BRAND if s else INK_MUTED for s in significant]
    stem_src = ColumnDataSource({"x0": lags, "y0": np.zeros(len(lags)), "x1": lags, "y1": vals, "color": colors})
    point_src = ColumnDataSource(
        {
            "x": lags,
            "y": vals,
            "color": colors,
            "sig": ["Significant" if s else "Not significant" for s in significant],
            "val": [f"{v:.3f}" for v in vals],
        }
    )
    p = figure(
        x_axis_label="Lag",
        y_axis_label=name,
        width=W,
        height=SUBPLOT_H,
        background_fill_color=PAGE_BG,
        border_fill_color=PAGE_BG,
        toolbar_location=None,
        min_border_left=180,
        min_border_right=50,
        min_border_bottom=border_bottom,
        min_border_top=border_top,
    )
    if figures:
        p.x_range = figures[0].x_range  # shared lag axis
    else:
        p.title.text = "acf-pacf · python · bokeh · anyplot.ai"
    p.segment("x0", "y0", "x1", "y1", source=stem_src, line_width=5, color="color", alpha=0.85)
    point_renderer = p.scatter("x", "y", source=point_src, size=12, color="color", alpha=0.9)

    p.add_layout(BoxAnnotation(bottom=-conf_bound, top=conf_bound, fill_alpha=0.08, fill_color=CI_COLOR, line_alpha=0))
    for bound in (conf_bound, -conf_bound):
        p.add_layout(
            Span(
                location=bound,
                dimension="width",
                line_dash="dashed",
                line_width=2.5,
                line_color=CI_COLOR,
                line_alpha=0.7,
            )
        )
    p.add_layout(Span(location=0, dimension="width", line_width=1.5, line_color=INK_SOFT, line_alpha=0.5))
    # Hover reads only the stem heads, the one layer that carries lag, value and status columns
    p.add_tools(
        HoverTool(
            renderers=[point_renderer], tooltips=[("Lag", "@x"), (name, "@val"), ("Status", "@sig")], mode="vline"
        )
    )
    if not figures:
        # Key for the colour coding and the bounds: empty proxy glyphs carry the legend entries
        p.scatter([np.nan], [np.nan], size=12, color=BRAND, legend_label="Significant lag")
        p.scatter([np.nan], [np.nan], size=12, color=INK_MUTED, legend_label="Within bounds")
        p.line([np.nan], [np.nan], line_dash="dashed", line_width=2.5, line_color=CI_COLOR, legend_label="95% bounds")
    figures.append(p)

p_acf, p_pacf = figures

# AR order read off the PACF: the run of significant lags from lag 1 before the first one inside the bounds
pacf_inside = np.abs(pacf_values[1:]) <= conf_bound
ar_order = int(np.argmax(pacf_inside)) if pacf_inside.any() else len(pacf_inside)
if ar_order >= 1:
    ar_lags = np.arange(1, ar_order + 1)
    p_pacf.scatter(ar_lags, pacf_values[ar_lags], size=22, color=AR_ACCENT, alpha=0.95, line_color=INK, line_width=2)
    p_pacf.add_layout(
        Label(
            x=ar_order + 1,
            y=float(pacf_values[1]),
            text=f"AR({ar_order}) identified",
            text_font_size="28pt",
            text_color=AR_ACCENT,
            text_font_style="bold",
            x_offset=5,
            y_offset=-5,
        )
    )

# Style: bokeh font sizes and theme-adaptive chrome on both subplots
for p in figures:
    p.title.text_font_size = "50pt"
    p.title.text_color = INK
    p.xaxis.axis_label_text_font_size = "42pt"
    p.yaxis.axis_label_text_font_size = "42pt"
    p.xaxis.major_label_text_font_size = "34pt"
    p.yaxis.major_label_text_font_size = "34pt"
    p.xaxis.axis_label_text_color = INK
    p.yaxis.axis_label_text_color = INK
    p.xaxis.major_label_text_color = INK_SOFT
    p.yaxis.major_label_text_color = INK_SOFT
    p.xaxis.axis_line_color = INK_SOFT
    p.yaxis.axis_line_color = INK_SOFT
    p.xaxis.major_tick_line_color = INK_SOFT
    p.yaxis.major_tick_line_color = INK_SOFT
    p.xaxis.minor_tick_line_color = None
    p.yaxis.minor_tick_line_color = None
    p.xgrid.grid_line_color = INK
    p.xgrid.grid_line_alpha = 0
    p.ygrid.grid_line_color = INK
    p.ygrid.grid_line_alpha = 0.15
    p.outline_line_color = None

legend = p_acf.legend[0]
legend.location = "top_right"
legend.label_text_font_size = "34pt"
legend.glyph_height = 40
legend.glyph_width = 40
legend.label_standoff = 16
legend.spacing = 12
legend.padding = 20
legend.background_fill_color = "#FFFDF6" if THEME == "light" else "#242420"
legend.background_fill_alpha = 0.9
legend.border_line_color = INK_SOFT
legend.label_text_color = INK_SOFT

layout = column(p_acf, p_pacf, spacing=5)

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(layout)

# Screenshot via Selenium headless Chrome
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
# CDP override forces an exact W x H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
