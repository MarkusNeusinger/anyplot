""" anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-30
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file (bokeh.py) from shadowing the real bokeh package
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, Range1d, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette, see prompts/default-style-guide.md
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette position 1 — one icon type and one color for every row (basic variant)
BRAND = "#009E73"

# Constants
ICON_UNIT = 5  # one icon stands for this many thousand tonnes
RADIUS = 0.34

# Columns
CATEGORY = "Fruit"  # role: category
PRODUCTION = "Production (thousand tonnes)"  # role: value

# Data
df = pd.DataFrame({CATEGORY: ["Apples", "Oranges", "Bananas", "Grapes", "Mangoes"], PRODUCTION: [35, 23, 17, 28, 11]})

# Plot: reads only df and the constants above
rows = df.dropna(subset=[PRODUCTION]).sort_values(PRODUCTION, ascending=False).reset_index(drop=True)
n_cats = len(rows)
rows["y"] = n_cats - 1 - rows.index
rows["n_full"] = (rows[PRODUCTION] // ICON_UNIT).astype(int)
rows["fraction"] = (rows[PRODUCTION] % ICON_UNIT) / ICON_UNIT
rows["n_icons"] = np.ceil(rows[PRODUCTION] / ICON_UNIT).astype(int)

full = pd.DataFrame(
    [(r[CATEGORY], r[PRODUCTION], j, r["y"]) for _, r in rows.iterrows() for j in range(r["n_full"])],
    columns=[CATEGORY, PRODUCTION, "x", "y"],
)
partial = rows[rows["fraction"] > 0].copy()
partial["x"] = partial["n_full"]
partial["end_angle"] = np.pi / 2 - partial["fraction"] * 2 * np.pi

max_icons = rows["n_icons"].max()

TITLE = "pictogram-basic · python · bokeh · anyplot.ai"
title_fs = f"{round(50 * min(1.0, 67 / len(TITLE)))}pt"

p = figure(
    width=3200,
    height=1800,
    x_range=Range1d(-0.65, max_icons + 0.65),
    y_range=Range1d(-1.25, n_cats - 0.15),
    toolbar_location=None,
    title=TITLE,
    min_border_left=240,
    min_border_bottom=120,
    min_border_top=110,
    min_border_right=230,
)

p.add_layout(
    Title(
        text=f"{CATEGORY} — Annual output in thousands of tonnes",
        text_font_size="28pt",
        text_color=INK_SOFT,
        align="center",
    ),
    "above",
)

# Full icons — circles with a page-colored stroke for definition
circles = p.circle(
    x="x",
    y="y",
    radius=RADIUS,
    source=ColumnDataSource(full),
    color=BRAND,
    alpha=0.90,
    line_color=PAGE_BG,
    line_width=3,
)
p.add_tools(
    HoverTool(renderers=[circles], tooltips=[("Category", f"@{{{CATEGORY}}}"), ("Production", f"@{{{PRODUCTION}}}k")])
)

# Partial icon: ghost circle with a wedge cut in proportion to the remainder
p.circle(
    x="x",
    y="y",
    radius=RADIUS,
    source=ColumnDataSource(partial),
    color=INK_SOFT,
    alpha=0.18,
    line_color=PAGE_BG,
    line_width=3,
)
p.wedge(
    x="x",
    y="y",
    radius=RADIUS,
    start_angle=np.pi / 2,
    end_angle="end_angle",
    direction="clock",
    source=ColumnDataSource(partial),
    color=BRAND,
    alpha=0.90,
    line_color=PAGE_BG,
    line_width=3,
)

# Value labels right of each row
for _, r in rows.iterrows():
    p.add_layout(
        Label(
            x=float(r["n_icons"]) - 1 + RADIUS + 0.2,
            y=float(r["y"]),
            text=f"{r[PRODUCTION]:g}k",
            text_font_size="34pt",
            text_color=INK_SOFT,
            text_baseline="middle",
            text_align="left",
        )
    )

# Legend key: the same icon the rows use, then its unit value
p.circle(x=[0], y=[-0.85], radius=RADIUS * 0.6, color=BRAND, alpha=0.90, line_color=PAGE_BG, line_width=3)
p.add_layout(
    Label(
        x=0.35,
        y=-0.85,
        text=f"= {ICON_UNIT * 1000:,} tonnes",
        text_font_size="32pt",
        text_color=INK_SOFT,
        text_baseline="middle",
    )
)

# Chrome
p.title.text_font_size = title_fs
p.title.align = "center"
p.title.text_color = INK

p.yaxis.ticker = FixedTicker(ticks=list(range(n_cats)))
p.yaxis.major_label_overrides = {int(y): str(c) for y, c in zip(rows["y"], rows[CATEGORY], strict=True)}
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK
p.xaxis.visible = False

p.outline_line_color = None
p.grid.grid_line_color = None
p.yaxis.axis_line_color = None
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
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
