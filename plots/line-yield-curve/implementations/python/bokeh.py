""" anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import base64
import sys


# Remove the script's own directory from sys.path so 'bokeh' resolves to the
# installed package, not this file (the filename 'bokeh.py' would shadow it).
sys.path.pop(0)

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Label, Legend, LegendItem, NumeralTickFormatter
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SLOPE_MIN = 0.5  # a 30Y minus 1M spread beyond this many points counts as normal (positive) or inverted (negative)

# Columns: set these to your table's column names
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Date"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
maturity_labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "2022-01-03": [0.05, 0.08, 0.22, 0.40, 0.78, 1.02, 1.37, 1.55, 1.63, 2.05, 2.07],
    "2006-12-29": [5.01, 5.04, 5.00, 4.94, 4.82, 4.76, 4.69, 4.68, 4.70, 4.93, 4.81],
    "2023-07-03": [5.47, 5.52, 5.56, 5.40, 4.87, 4.56, 4.18, 4.09, 3.96, 4.22, 4.03],
}
df = pd.DataFrame(
    {
        DATE: [d for d in curves for _ in maturity_labels],
        MATURITY: maturity_labels * len(curves),
        MATURITY_YEARS: maturity_years * len(curves),
        YIELD: [y for values in curves.values() for y in values],
    }
)

# Plot: reads only df and the constants above
dates = list(df[DATE].unique())
ticks = df.drop_duplicates(MATURITY_YEARS)
title = "line-yield-curve · python · bokeh · anyplot.ai"
y_low, y_high = df[YIELD].min(), df[YIELD].max()
x_low, x_high = df[MATURITY_YEARS].min(), df[MATURITY_YEARS].max()

# Figure — canonical 3200×1800, toolbar disabled in constructor to prevent PNG height drift
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=MATURITY,
    y_axis_label=YIELD,
    x_axis_type="log",
    x_range=(x_low * 0.75, x_high * 1.4),
    y_range=(y_low - 0.45, y_high + 0.75),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# One line + marker series per date; the shape name comes from the 30Y–1M spread
legend_items = []
inversion_floor = None
for i, date in enumerate(dates):
    rows = df[df[DATE] == date].sort_values(MATURITY_YEARS)
    source = ColumnDataSource(rows)
    spread = rows[YIELD].iloc[-1] - rows[YIELD].iloc[0]
    inverted = spread < -SLOPE_MIN
    shape = "Normal" if spread > SLOPE_MIN else "Inverted" if inverted else "Flat"
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]

    # Inversion zone: where short-term yields exceed the 30Y long-end yield
    if inverted:
        long_end = rows[YIELD].iloc[-1]
        above = rows[rows[YIELD] > long_end]
        inversion_floor = long_end
        shade = ColumnDataSource({"x": above[MATURITY_YEARS], "y1": np.full(len(above), long_end), "y2": above[YIELD]})
        p.varea(x="x", y1="y1", y2="y2", source=shade, fill_color=color, fill_alpha=0.18)

    line = p.line(
        x=MATURITY_YEARS,
        y=YIELD,
        source=source,
        line_width=4.5,
        line_color=color,
        line_dash=[12, 6] if inverted else "solid",
    )
    scatter = p.scatter(
        x=MATURITY_YEARS, y=YIELD, source=source, size=16, fill_color=color, line_color=PAGE_BG, line_width=2.5
    )
    legend_items.append(LegendItem(label=f"{date} — {shape}", renderers=[line, scatter]))

# Subtitle sits in the free band above the curves
subtitle = Label(
    x=x_low * 0.85,
    y=y_high + 0.7,
    text="U.S. Treasury Yield Curves — normal, flat, and inverted term structures",
    text_font_size="28pt",
    text_color=INK_MUTED,
    text_baseline="top",
)
p.add_layout(subtitle)

# Inversion annotation under the shaded zone, only when a curve is inverted
if inversion_floor is not None:
    inversion_label = Label(
        x=x_low * 0.85,
        y=inversion_floor - 0.3,
        text="Inversion zone: short-term yields exceed long-term",
        text_font_size="28pt",
        text_color=INK_SOFT,
        text_font_style="italic",
    )
    p.add_layout(inversion_label)

# Legend in the free band right of the normal curve, below the flat and inverted curves
legend = Legend(items=legend_items, location="center_right")
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.glyph_width = 55
legend.glyph_height = 32
legend.spacing = 16
legend.padding = 28
legend.margin = 30
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
p.add_layout(legend)

# Maturity string labels at each maturity's true position on the log axis
p.xaxis.ticker = list(ticks[MATURITY_YEARS])
p.xaxis.major_label_overrides = dict(zip(ticks[MATURITY_YEARS], ticks[MATURITY], strict=True))

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid — subtle y-axis only, x-grid hidden
p.xgrid.grid_line_alpha = 0
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_width = 1

p.yaxis.formatter = NumeralTickFormatter(format="0.0")

# Save interactive HTML (catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome — use CDP captureBeyondViewport to get exact W×H
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme's page colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
screenshot = driver.execute_cdp_cmd(
    "Page.captureScreenshot",
    {"format": "png", "captureBeyondViewport": True, "clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}},
)
Path(f"plot-{THEME}.png").write_bytes(base64.b64decode(screenshot["data"]))
driver.quit()
