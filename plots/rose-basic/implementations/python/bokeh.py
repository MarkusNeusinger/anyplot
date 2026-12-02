"""anyplot.ai
rose-basic: Basic Rose Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Remove this script's directory from sys.path to prevent bokeh.py from
# shadowing the installed bokeh package when Python adds the script dir.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"

# Columns: set these to your table's column names
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall.csv")
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
values = [85, 70, 65, 45, 30, 20, 15, 25, 40, 60, 75, 90]
df = pd.DataFrame({MONTH: months, RAINFALL: values})

# Plot
max_val = df[RAINFALL].max()
n = len(df)
angle_width = 2 * np.pi / n

# Calculate wedge angles (equal slices, first category centered at top/north)
start_angles = np.array([np.pi / 2 + angle_width / 2 - i * angle_width for i in range(n)])
end_angles = start_angles - angle_width
center_angles = (start_angles + end_angles) / 2

# Radial scale: round up to a multiple of 20 so the rings sit at round values
magnitude = 10 ** np.floor(np.log10(max_val / 5))
ring_step = magnitude * next(m for m in (1, 2, 5, 10) if m * magnitude * 5 >= max_val)
scale_max = np.ceil(max_val / ring_step) * ring_step
ring_values = [ring_step * k for k in range(1, int(round(scale_max / ring_step)) + 1)]
radii = df[RAINFALL] / scale_max

# Brand green with alpha varying by rainfall intensity
alphas = 0.35 + 0.65 * (df[RAINFALL] / max_val)

source = ColumnDataSource(
    data={
        "start_angle": start_angles,
        "end_angle": end_angles,
        "radius": radii,
        "alphas": alphas,
        "month": df[MONTH],
        "value": df[RAINFALL],
    }
)

# Square canvas — rose charts are radially symmetric with no preferred
# horizontal axis, so a 2400x2400 square uses the frame better than a
# 16:9 landscape (which leaves unused margins beside the circle).
W = H = 2400

# Create figure
p = figure(
    width=W,
    height=H,
    title="rose-basic · python · bokeh · anyplot.ai",
    x_range=(-1.5, 1.5),
    y_range=(-1.5, 1.5),
    match_aspect=True,
    tools="",
    toolbar_location=None,
)

# Draw wedges (rose petals) with a hover tooltip — a genuinely bokeh-
# distinctive feature the static PNG can't show but the HTML artifact can.
wedge_renderer = p.wedge(
    x=0,
    y=0,
    radius="radius",
    start_angle="end_angle",
    end_angle="start_angle",
    source=source,
    fill_color=BRAND,
    fill_alpha="alphas",
    line_color=PAGE_BG,
    line_width=2,
    hover_fill_alpha=1.0,
    hover_line_color=INK,
)
p.add_tools(HoverTool(renderers=[wedge_renderer], tooltips=[(MONTH, "@month"), (RAINFALL, "@value")]))

# Radial gridlines (concentric circles)
# (drawn as circles so they match the wedges exactly)
for v in ring_values:
    p.circle(
        x=0,
        y=0,
        radius=v / scale_max,
        fill_color=None,
        line_color=INK,
        line_alpha=0.22,
        line_width=1.5,
        line_dash="dashed",
    )

# Radial divider lines from center
for i in range(n):
    angle = np.pi / 2 - i * angle_width
    p.line([0, 1.05 * np.cos(angle)], [0, 1.05 * np.sin(angle)], line_color=INK, line_alpha=0.18, line_width=1)

# Month labels centered outside each wedge
label_radius = 1.18
for i, month in enumerate(df[MONTH]):
    angle = center_angles[i]
    p.text(
        x=[label_radius * np.cos(angle)],
        y=[label_radius * np.sin(angle)],
        text=[month],
        text_align="center",
        text_baseline="middle",
        text_font_size="42pt",
        text_color=INK,
    )

# Rainfall scale labels (actual mm values, right side)
for v in ring_values:
    p.text(
        x=[1.25], y=[v / scale_max], text=[f"{v:g} mm"], text_font_size="34pt", text_color=INK_SOFT, text_align="left"
    )

# Title and chrome
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.title.text_font_style = "normal"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Hide axes (not needed for rose chart)
p.axis.visible = False
p.grid.visible = False

# Write the interactive HTML (also a required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot it with headless Chrome — export_png's chromedriver probe is
# unreliable in this environment, so render the saved HTML directly instead.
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
