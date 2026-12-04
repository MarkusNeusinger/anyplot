""" anyplot.ai
curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-04
"""

import os
import sys
import time
from pathlib import Path


# Remove the script's own directory from sys.path so 'bokeh' resolves to the
# installed package, not this file (bokeh.py in the same directory).
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.abspath(os.path.dirname(__file__) or ".")]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_TOTAL = IMPRINT_PALETTE[0]  # brand green: the U-shaped key curve
COLOR_BIAS = IMPRINT_PALETTE[2]  # blue: semantic fit with the underfitting zone
COLOR_VARIANCE = IMPRINT_PALETTE[1]  # purple: the overfitting zone

# Column constants
COMPLEXITY = "Model Complexity"  # role: model_complexity
BIAS = "Bias²"  # role: bias_squared
VARIANCE = "Variance"  # role: variance
NOISE = "Irreducible Error"  # role: irreducible_error
TOTAL = "Total Error"  # role: total_error

# Data: replace this block with your own table, for example df = pd.read_csv("errors.csv")
# Theoretical bias-variance curves (generated, not empirical)
complexity = np.linspace(0.1, 10, 100)
bias_squared = 4.0 / (1 + complexity) ** 1.2
variance = 0.15 * complexity**1.3
irreducible_error = np.full_like(complexity, 0.5)
df = pd.DataFrame(
    {
        COMPLEXITY: complexity,
        BIAS: bias_squared,
        VARIANCE: variance,
        NOISE: irreducible_error,
        TOTAL: bias_squared + variance + irreducible_error,
    }
)

# Plot
title_str = "curve-bias-variance-tradeoff · python · bokeh · anyplot.ai"

best = df[TOTAL].idxmin()
optimal_complexity = df.loc[best, COMPLEXITY]
optimal_error = df.loc[best, TOTAL]
x_max = df[COMPLEXITY].max() * 1.05
y_max = df[TOTAL].max() * 1.5
ANNOT = "34pt"
LINE_STYLES = {BIAS: [28, 14], VARIANCE: [4, 12, 28, 12], NOISE: [14, 10], TOTAL: "solid"}
LINE_COLORS = {BIAS: COLOR_BIAS, VARIANCE: COLOR_VARIANCE, NOISE: INK_SOFT, TOTAL: COLOR_TOTAL}
LINE_WIDTHS = {BIAS: 6, VARIANCE: 6, NOISE: 5, TOTAL: 8}


def curve_at(column, x):
    """The curve's value at complexity x, so labels sit on their own curve."""
    return float(np.interp(x, df[COMPLEXITY], df[column]))


source = ColumnDataSource(df)

p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_axis_label=COMPLEXITY,
    y_axis_label="Prediction Error",
    x_range=(0, x_max),
    y_range=(0, y_max),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Shaded underfitting / overfitting zones
p.add_layout(BoxAnnotation(left=0, right=optimal_complexity, fill_alpha=0.07, fill_color=COLOR_BIAS))
p.add_layout(BoxAnnotation(left=optimal_complexity, right=x_max, fill_alpha=0.07, fill_color=COLOR_VARIANCE))

# Curves: Total Error drawn last, on top
for column in (NOISE, BIAS, VARIANCE, TOTAL):
    p.line(
        COMPLEXITY,
        column,
        source=source,
        line_width=LINE_WIDTHS[column],
        line_color=LINE_COLORS[column],
        line_dash=LINE_STYLES[column],
        legend_label=column,
    )

# Optimal complexity: vertical guide + marker at the minimum of the total error
p.add_layout(Span(location=optimal_complexity, dimension="height", line_color=INK, line_width=2, line_alpha=0.7))
p.scatter([optimal_complexity], [optimal_error], size=26, color=COLOR_TOTAL, line_color=PAGE_BG, line_width=3)

# Direct curve labels, each placed from its own curve's value at the label's x
for column, x, below in ((BIAS, 1.7, False), (VARIANCE, 7.4, True), (NOISE, 6.0, False)):
    y = curve_at(column, x) + (-0.4 if below else 0.1)
    style = "italic" if column == NOISE else "bold"
    p.add_layout(
        Label(x=x, y=y, text=column, text_font_size=ANNOT, text_color=LINE_COLORS[column], text_font_style=style)
    )
label_x = 6.4
label_y = curve_at(TOTAL, label_x + 1.0) + 0.05
p.add_layout(
    Label(x=label_x, y=label_y, text=TOTAL, text_font_size=ANNOT, text_color=COLOR_TOTAL, text_font_style="bold")
)
p.add_layout(
    Label(
        x=optimal_complexity + 0.3,
        y=optimal_error - 0.75,
        text="Optimal",
        text_font_size=ANNOT,
        text_color=INK,
        text_font_style="bold",
    )
)

# Zone labels flank the guide; the formula sits clear of the curves on the overfitting side
zone_y = y_max * 0.9
p.add_layout(
    Label(
        x=optimal_complexity - 0.3,
        y=zone_y,
        text="Underfitting (High Bias)",
        text_align="right",
        text_font_size=ANNOT,
        text_color=COLOR_BIAS,
    )
)
p.add_layout(
    Label(
        x=optimal_complexity + 0.3,
        y=zone_y,
        text="Overfitting (High Variance)",
        text_font_size=ANNOT,
        text_color=COLOR_VARIANCE,
    )
)
p.add_layout(
    Label(
        x=optimal_complexity + 0.3,
        y=zone_y - 0.55,
        text=f"{TOTAL} = {BIAS} + {VARIANCE} + {NOISE}",
        text_font_size=ANNOT,
        text_color=INK_SOFT,
        text_font_style="italic",
    )
)

# Text sizing
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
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

# Grid — Y-axis grid only for line charts
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Background and chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Legend
p.legend.location = "top_right"
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.glyph_width = 60
p.legend.glyph_height = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20

# Save HTML (interactive artifact) + PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

# The viewport is pinned to the figure size via CDP below.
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
