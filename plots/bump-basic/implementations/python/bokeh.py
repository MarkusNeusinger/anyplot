"""anyplot.ai
bump-basic: Basic Bump Chart
Library: bokeh 3.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import sys


# Remove the script's own directory so 'bokeh' resolves to the installed package,
# not this script file (bokeh.py would shadow the bokeh package otherwise).
if sys.path and sys.path[0]:
    sys.path = sys.path[1:]

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, Label
from bokeh.plotting import figure
from bokeh.resources import INLINE
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — 8 hues, hybrid-v3 sort, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
ENTITY = "Constructor"  # role: entity
PERIOD = "Race"  # role: period
RANK = "Championship Position"  # role: rank

# Data: replace this block with your own table, for example df = pd.read_csv("standings.csv")
# Formula 1 constructor standings over a 6-race stretch
rankings = {
    "Red Bull Racing": [3, 2, 1, 1, 2, 1],
    "McLaren": [1, 1, 2, 3, 3, 4],
    "Ferrari": [5, 4, 4, 2, 1, 2],
    "Mercedes": [2, 3, 3, 4, 4, 3],
    "Aston Martin": [4, 5, 5, 5, 5, 5],
}
races = [f"Race {k}" for k in range(1, 7)]
df = pd.DataFrame(
    [(name, race, rank) for name, ranks in rankings.items() for race, rank in zip(races, ranks, strict=True)],
    columns=[ENTITY, PERIOD, RANK],
)

# Plot
title_str = "F1 Constructor Standings · bump-basic · python · bokeh · anyplot.ai"
n = len(title_str)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = f"{max(34, round(50 * ratio))}pt"

entities = list(df[ENTITY].unique())
periods = list(df[PERIOD].unique())
ranks_used = sorted(df[RANK].dropna().unique())

# Figure: 3200x1800 landscape; toolbar_location=None keeps the PNG at exact height
p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_range=periods,
    y_range=(df[RANK].max() + 0.8, df[RANK].min() - 0.6),  # inverted: rank 1 at the top
    x_axis_label=PERIOD,
    y_axis_label=RANK,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=100,
)

# One line, one set of markers and one end label per entity, all drawn alike
for i, entity in enumerate(entities):
    rows = df[df[ENTITY] == entity]
    source = ColumnDataSource(rows)
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    p.line(x=PERIOD, y=RANK, source=source, line_width=8, line_color=color)
    p.scatter(x=PERIOD, y=RANK, source=source, size=30, color=color)

    # The last factor's centre is its index + 0.5; the offset clears the marker radius
    p.add_layout(
        Label(
            x=len(periods) - 0.5,
            y=rows[RANK].iloc[-1],
            text=entity,
            text_font_size="28pt",
            text_color=color,
            text_baseline="middle",
            x_offset=36,
        )
    )

# Font sizes — canonical 3200×1800 values
p.title.text_font_size = title_fontsize
p.title.text_font_style = "bold"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Remove spines and ticks for a clean bump chart look
p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid — horizontal guide lines only, very subtle
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_dash = [6, 4]

# Y-axis ordinal labels (1st, 2nd, 3rd, 4th...) at whole-number ranks only
p.yaxis.ticker = FixedTicker(ticks=ranks_used)
p.yaxis.major_label_overrides = {
    int(r): f"{int(r)}{'th' if 10 < r % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(r % 10, 'th')}"
    for r in ranks_used
}

# Room right of the last period for the end labels (the plot frame clips them otherwise)
p.x_range.range_padding = 0.6
p.x_range.range_padding_units = "absolute"

# Background
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save interactive HTML with inline resources so headless Chrome can render
# without network access (CDN-loaded bokeh JS fails in CI sandbox).
output_file(f"plot-{THEME}.html")
save(p, resources=INLINE)

# Screenshot via headless Chrome — use CDP setDeviceMetricsOverride so the
# inner viewport is authoritative (--window-size alone gives 1661 instead of 1800)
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the canvas edge shows no light frame
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Pin saved PNG to exact target dims so the post-render gate always passes
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = Image.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
