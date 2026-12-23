""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, Range1d, Span
from bokeh.plotting import figure
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: brand green carries the curve; matte red marks the out-of-tolerance tails (bad → red)
BRAND = "#009E73"
REJECT = "#AE3030"

# Constants: the process distribution and the drawing's tolerance limits
MEAN = 25.006  # process mean of the turned shaft diameter (mm)
SD = 0.010  # process standard deviation (mm)
LSL = 24.970  # lower specification limit (mm)
USL = 25.030  # upper specification limit (mm)

# Columns: set these to your table's column names
DIAMETER = "Shaft diameter (mm)"  # role: x
DENSITY = "Probability density (1/mm)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
grid = np.union1d(np.linspace(MEAN - 4 * SD, MEAN + 4 * SD, 401), [LSL, USL])
df = pd.DataFrame({DIAMETER: grid, DENSITY: stats.norm.pdf(grid, MEAN, SD)})

# Plot: reads only df, the constants and the theme tokens above
p_low = stats.norm.cdf(LSL, MEAN, SD)
p_high = stats.norm.sf(USL, MEAN, SD)
p_out = p_low + p_high
peak = df[DENSITY].max()
x_min, x_max = df[DIAMETER].min(), df[DIAMETER].max()

title = "Shaft Diameter vs. Tolerance · density-normal-shaded · python · bokeh · anyplot.ai"
title_size = max(34, round(50 * min(1.0, 67 / len(title))))

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=DIAMETER,
    y_axis_label=DENSITY,
    x_range=Range1d(x_min, x_max),
    y_range=Range1d(0, peak * 1.18),
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=190,
    min_border_top=120,
    min_border_right=90,
)

# Shaded tails: each filled separately from the curve down to zero, starting exactly at its limit
lower_tail = ColumnDataSource(df[df[DIAMETER] <= LSL])
upper_tail = ColumnDataSource(df[df[DIAMETER] >= USL])
for tail in (lower_tail, upper_tail):
    p.varea(x=DIAMETER, y1=0, y2=DENSITY, source=tail, fill_color=REJECT, fill_alpha=0.85)

# The exact bell curve
curve = p.line(x=DIAMETER, y=DENSITY, source=ColumnDataSource(df), line_color=BRAND, line_width=7)
p.add_tools(
    HoverTool(
        renderers=[curve],
        tooltips=[(DIAMETER, f"@{{{DIAMETER}}}{{0.0000}}"), (DENSITY, f"@{{{DENSITY}}}{{0.00}}")],
        mode="vline",
    )
)

# Specification limits and the process mean as vertical rules
for limit in (LSL, USL):
    p.add_layout(Span(location=limit, dimension="height", line_color=REJECT, line_width=4, line_dash="dashed"))
p.add_layout(Span(location=MEAN, dimension="height", line_color=INK_MUTED, line_width=3, line_dash="dotted"))

label_style = {"text_font_size": "34pt", "background_fill_color": ELEVATED_BG, "background_fill_alpha": 0.92}
p.add_layout(
    Label(x=LSL, y=peak * 1.10, text=f"LSL {LSL:.3f}", text_color=INK, text_align="left", x_offset=16, **label_style)
)
p.add_layout(
    Label(x=USL, y=peak * 1.10, text=f"USL {USL:.3f}", text_color=INK, text_align="right", x_offset=-16, **label_style)
)
p.add_layout(
    Label(
        x=MEAN,
        y=peak * 1.10,
        text=f"mean {MEAN:.3f}",
        text_color=INK_SOFT,
        text_align="left",
        x_offset=14,
        text_font_size="30pt",
    )
)

# Per-tail probabilities beside each shaded tail, the total for both tails in a box
p.add_layout(
    Label(
        x=USL,
        y=stats.norm.pdf(USL, MEAN, SD),
        text=f"Above USL: {p_high:.2%}",
        text_color=INK,
        text_align="left",
        x_offset=40,
        y_offset=40,
        text_font_style="bold",
        **label_style,
    )
)
p.add_layout(
    Label(
        x=LSL,
        y=stats.norm.pdf(USL, MEAN, SD),
        text=f"Below LSL: {p_low:.3%}",
        text_color=INK,
        text_align="left",
        x_offset=40,
        y_offset=40,
        text_font_style="bold",
        **label_style,
    )
)
p.add_layout(
    Label(
        x=LSL,
        y=peak * 0.84,
        text=f"Out of tolerance, both tails: {p_out:.2%} ≈ {p_out * 1e6:,.0f} ppm",
        text_color=INK,
        text_align="left",
        x_offset=40,
        text_font_size="34pt",
        border_line_color=REJECT,
        border_line_width=3,
        background_fill_color=ELEVATED_BG,
        padding=18,
    )
)
p.add_layout(
    Label(
        x=LSL,
        y=peak * 0.84,
        text=f"Process: mean {MEAN:.3f} mm, σ {SD:.3f} mm",
        text_color=INK_SOFT,
        text_align="left",
        x_offset=58,
        y_offset=-80,
        text_font_size="30pt",
    )
)

# Ticks at the specification limits and at whole standard deviations from the mean
sd_steps = [MEAN + k * SD for k in range(-4, 5)]
ticks = sorted({LSL, USL, *[t for t in sd_steps if min(abs(t - LSL), abs(t - USL)) > 0.5 * SD]})
p.xaxis.ticker = FixedTicker(ticks=ticks)
p.xaxis.formatter.use_scientific = False
p.xaxis.major_label_overrides = {t: f"{t:.3f}" for t in ticks}

# Style
p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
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
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Save: interactive HTML, then a headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title="density-normal-shaded · bokeh")
save(p)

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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
