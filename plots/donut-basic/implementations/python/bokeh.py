""" anyplot.ai
donut-basic: Basic Donut Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from math import cos, pi, sin
from pathlib import Path


# Prevent this file from shadowing the installed bokeh package
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from bokeh.transform import cumsum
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

# Columns
CATEGORY = "Department"  # role: category
VALUE = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {CATEGORY: ["Engineering", "Operations", "Marketing", "Sales", "Support"], VALUE: [480, 210, 155, 125, 55]}
)

# Plot
ANGLE = "angle"
SHARE = "share"
COLOR = "color"
LABEL_COLOR = "label_color"
PCT = "pct"
total = df[VALUE].sum()
df[SHARE] = df[VALUE] / total
df[ANGLE] = df[SHARE] * 2 * pi
df[PCT] = [f"{s:.1%}" for s in df[SHARE]]
df[COLOR] = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))]


def label_color(hex_color):
    """Dark ink on light segment colors, light ink on dark ones (perceived brightness)."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255.0 for i in (1, 3, 5))
    return "#1A1A17" if 0.299 * r + 0.587 * g + 0.114 * b >= 0.45 else "#F0EFE8"


df[LABEL_COLOR] = df[COLOR].map(label_color)
source = ColumnDataSource(df)

# Title — length-scaled fontsize (baseline 50pt for 67-char title)
title_str = "Budget by Department · donut-basic · python · bokeh · anyplot.ai"
n = len(title_str)
title_fontsize = f"{round(50 * (67 / n if n > 67 else 1.0))}pt"

# Figure — square canvas 2400×2400 for circular shapes
p = figure(
    width=2400,
    height=2400,
    title=title_str,
    toolbar_location=None,
    tools="",
    x_range=(-1.25, 1.25),
    y_range=(-1.25, 1.25),
    min_border_top=120,
    min_border_bottom=60,
    min_border_left=60,
    min_border_right=180,
)

# Donut ring
renderer = p.annular_wedge(
    x=0,
    y=0,
    inner_radius=0.62,
    outer_radius=1.0,
    start_angle=cumsum(ANGLE, include_zero=True),
    end_angle=cumsum(ANGLE),
    line_color=PAGE_BG,
    line_width=5,
    fill_color=COLOR,
    legend_field=CATEGORY,
    source=source,
)

# HoverTool — Bokeh's signature interactive feature (active in HTML output)
hover = HoverTool(
    renderers=[renderer],
    tooltips=[(f"{CATEGORY}", f"@{{{CATEGORY}}}"), (f"{VALUE}", f"@{{{VALUE}}}"), ("Share", f"@{PCT}")],
)
p.add_tools(hover)

# Percentage labels at ring midpoint
cumulative_starts = np.cumsum(df[ANGLE]) - df[ANGLE]
for pct, start, ang, lc in zip(df[PCT], cumulative_starts, df[ANGLE], df[LABEL_COLOR], strict=True):
    mid = start + ang / 2
    p.add_layout(
        Label(
            x=0.815 * cos(mid),
            y=0.815 * sin(mid),
            text=pct,
            text_font_size="34pt",
            text_color=lc,
            text_font_style="bold",
            text_align="center",
            text_baseline="middle",
        )
    )

# Center metric — key summary in the hollow ring; Engineering callout for data storytelling
p.add_layout(
    Label(
        x=0,
        y=0.14,
        text="Total budget",
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="center",
        text_baseline="middle",
    )
)
p.add_layout(
    Label(
        x=0,
        y=-0.06,
        text=f"${total:,}K",
        text_font_size="72pt",
        text_color=INK,
        text_font_style="bold",
        text_align="center",
        text_baseline="middle",
    )
)
# Style — theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = title_fontsize
p.title.text_color = INK
p.title.align = "center"
p.title.text_font_style = "bold"

p.axis.visible = False
p.grid.visible = False

p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.title = CATEGORY
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.location = "top_right"
p.legend.spacing = 14
p.legend.padding = 18
p.legend.glyph_height = 40
p.legend.glyph_width = 40

# Save — interactive HTML + headless-Chrome screenshot (export_png unavailable in CI)
output_file(f"plot-{THEME}.html")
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

# Ensure exact canvas dimensions — pad/crop if browser clips or adds chrome
from PIL import Image as _PILImage


_img = _PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = _PILImage.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
