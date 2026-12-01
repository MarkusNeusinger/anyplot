""" anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os
import sys


# Running as `python bokeh.py` adds this file's directory to sys.path[0],
# shadowing the installed bokeh package. Strip it before importing.
_this_dir = os.path.dirname(os.path.abspath(__file__))
_orig_path = sys.path.copy()
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import math
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


sys.path = _orig_path

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per ring in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 28, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
fractions = (df[VALUE].astype(float) / df[GOAL].astype(float)).tolist()

# Ring geometry: first metric outermost, centered at (CX, CY)
CX, CY = 0.0, 0.10
RING_PITCH = 0.72 / len(df)  # 0.24 for three rings; shrinks so more rings still fit
RING_WIDTH = 0.75 * RING_PITCH
outer_radii = [0.80 - i * RING_PITCH for i in range(len(df))]
inner_radii = [r - RING_WIDTH for r in outer_radii]
mid_radii = [(o + i) / 2 for o, i in zip(outer_radii, inner_radii, strict=True)]
CAP_R = 0.28 * RING_WIDTH  # radius of rounded end-cap circles, kept below the ring gap (0.06) to avoid bleed

title = "gauge-activity-rings · python · bokeh · anyplot.ai"
W, H = 2400, 2400

# Figure — square canvas, axes hidden, match_aspect ensures circles are circular
p = figure(
    width=W,
    height=H,
    title=title,
    toolbar_location=None,
    x_range=(-1.4, 1.4),
    y_range=(-1.4, 1.4),
    match_aspect=True,
    min_border_bottom=60,
    min_border_left=60,
    min_border_top=100,
    min_border_right=60,
)

p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.outline_line_width = 0
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

# Draw rings outer → inner
for color, frac, outer_r, inner_r, mid_r in zip(
    IMPRINT_PALETTE, fractions, outer_radii, inner_radii, mid_radii, strict=False
):
    # Faint background track: full circle at low opacity
    p.annular_wedge(
        x=CX,
        y=CY,
        inner_radius=inner_r,
        outer_radius=outer_r,
        start_angle=0,
        end_angle=2 * math.pi,
        color=color,
        alpha=0.18 if THEME == "dark" else 0.13,
        line_color=None,
    )

    display_frac = min(frac, 1.0)
    if display_frac > 0.001:
        # Arc sweeps clockwise from 12 o'clock (π/2) to end angle
        start_a = math.pi / 2
        end_a = start_a - display_frac * 2 * math.pi

        p.annular_wedge(
            x=CX,
            y=CY,
            inner_radius=inner_r,
            outer_radius=outer_r,
            start_angle=start_a,
            end_angle=end_a,
            direction="clock",
            color=color,
            alpha=1.0,
            line_color=None,
        )

        # Rounded end caps: circles placed at the midline of the ring band
        p.circle(
            x=CX + mid_r * math.cos(start_a),
            y=CY + mid_r * math.sin(start_a),
            radius=CAP_R,
            color=color,
            alpha=1.0,
            line_color=None,
        )
        p.circle(
            x=CX + mid_r * math.cos(end_a),
            y=CY + mid_r * math.sin(end_a),
            radius=CAP_R,
            color=color,
            alpha=1.0,
            line_color=None,
        )

# Center text: average completion across all rings
avg_pct = int(pd.Series(fractions).mean() * 100)
p.text(
    x=[CX],
    y=[CY + 0.035],
    text=[f"{avg_pct}%"],
    text_color=INK,
    text_font_size="62pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
)
p.text(
    x=[CX],
    y=[CY - 0.055],
    text=["avg complete"],
    text_color=INK_MUTED,
    text_font_size="21pt",
    text_align="center",
    text_baseline="middle",
)

# Legend below the rings: dot · name · value/goal · percentage
leg_y0 = CY - outer_radii[0] - 0.22
gap = 0.19
dot_r = 0.048
lx_left = -0.78

for i, (metric, val, goal, unit, frac) in enumerate(
    zip(df[METRIC], df[VALUE], df[GOAL], df[UNIT], fractions, strict=True)
):
    ly = leg_y0 - i * gap

    p.circle(x=lx_left, y=ly, radius=dot_r, color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], alpha=1.0, line_color=None)

    p.text(
        x=[lx_left + 0.12],
        y=[ly],
        text=[metric],
        text_color=INK,
        text_font_size="34pt",
        text_font_style="bold",
        text_align="left",
        text_baseline="middle",
    )
    p.text(
        x=[lx_left + 0.52],
        y=[ly],
        text=[f"{val} / {goal} {unit}"],
        text_color=INK_SOFT,
        text_font_size="30pt",
        text_align="left",
        text_baseline="middle",
    )
    p.text(
        x=[0.70],
        y=[ly],
        text=[f"{int(frac * 100)}%"],
        text_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        text_font_size="36pt",
        text_font_style="bold",
        text_align="right",
        text_baseline="middle",
    )

# Save interactive HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome (Selenium 4, driver auto-resolved)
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
# Pin the viewport exactly to W x H, then paint the page in the theme color so the
# anti-aliased canvas edge shows no light line.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
