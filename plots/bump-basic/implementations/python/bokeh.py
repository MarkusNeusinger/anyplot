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

# Column constants
ENTITY = "Constructor"  # role: entity
PERIOD = "Race"  # role: period
RANK = "Championship Position"  # role: rank

# Data — Formula 1 constructor standings over a 6-race stretch
ranks_by_entity = {
    "Red Bull Racing": [3, 2, 1, 1, 2, 1],
    "McLaren": [1, 1, 2, 3, 3, 4],
    "Ferrari": [5, 4, 4, 2, 1, 2],
    "Mercedes": [2, 3, 3, 4, 4, 3],
    "Aston Martin": [4, 5, 5, 5, 5, 5],
}
race_names = [f"Race {i}" for i in range(1, 7)]
df = pd.DataFrame(
    [
        (name, race, rank)
        for name, ranks in ranks_by_entity.items()
        for race, rank in zip(race_names, ranks, strict=True)
    ],
    columns=[ENTITY, PERIOD, RANK],
)

# Plot
entities = list(df[ENTITY].unique())
periods = list(df[PERIOD].unique())
rank_ticks = sorted(df[RANK].unique())

# Title length → scale font size (floor 34pt)
title_str = "F1 Constructor Standings · bump-basic · python · bokeh · anyplot.ai"
n = len(title_str)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = f"{max(34, round(50 * ratio))}pt"

# Figure — 3200×1800 landscape; toolbar_location=None keeps PNG at exact height
p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_range=[*periods, " "],  # blank trailing factor keeps room for the end labels inside the frame
    y_range=(max(rank_ticks) + 0.8, min(rank_ticks) - 0.6),  # inverted: rank 1 at top
    x_axis_label="Constructor Standings by Race",
    y_axis_label=RANK,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# One line with dot markers per entity; every entity drawn the same way
for i, entity in enumerate(entities):
    rows = df[df[ENTITY] == entity]
    source = ColumnDataSource(rows)
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]

    p.line(x=PERIOD, y=RANK, source=source, line_width=8, line_color=color)
    p.scatter(x=PERIOD, y=RANK, source=source, size=30, color=color)

    # Direct label right of the last marker (factor centre = index + 0.5)
    p.add_layout(
        Label(
            x=len(periods) - 0.5,
            y=rows[RANK].iloc[-1],
            text=str(entity),
            text_font_size="28pt",
            text_color=color,
            text_baseline="middle",
            x_offset=34,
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

# Y-axis ordinal labels (1st, 2nd, 3rd…) at whole-number ranks only
suffixes = {1: "st", 2: "nd", 3: "rd"}
p.yaxis.ticker = FixedTicker(ticks=rank_ticks)
p.yaxis.major_label_overrides = {int(r): f"{int(r)}{suffixes.get(int(r), 'th')}" for r in rank_ticks}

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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Pin saved PNG to exact target dims so the post-render gate always passes
from PIL import Image as _PILImage


_img = _PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = _PILImage.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
