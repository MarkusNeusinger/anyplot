""" anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Remove script dir from sys.path so 'bokeh.py' doesn't shadow the installed bokeh package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p != _here]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, TeeHead, Whisker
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
GROUP = "Experimental Group"  # role: x
RESPONSE = "Response Value (units)"  # role: y
ERR_LOW = "Lower error"  # role: error
ERR_HIGH = "Upper error"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("results.csv")
df = pd.DataFrame(
    {
        GROUP: ["Control", "Treatment A", "Treatment B", "Treatment C", "Treatment D", "Treatment E"],
        RESPONSE: [25.3, 38.7, 42.1, 35.8, 48.2, 31.5],
        ERR_LOW: [2.1, 3.5, 2.8, 6.5, 4.8, 2.5],
        ERR_HIGH: [2.1, 3.5, 2.8, 2.8, 2.2, 2.5],
    }
)

# Plot
df["upper"] = df[RESPONSE] + df[ERR_HIGH]
df["lower"] = df[RESPONSE] - df[ERR_LOW]

# Canvas: 3200×1800 (landscape) — hard rule, no deviation
W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    x_range=list(df[GROUP]),
    title="errorbar-basic · python · bokeh · anyplot.ai",
    x_axis_label=GROUP,
    y_axis_label=RESPONSE,
    toolbar_location=None,
    tools="",
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# One whisker and one marker per group so each takes its own Imprint color
for i, (_, row) in enumerate(df.iterrows()):
    col = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    grp_source = ColumnDataSource(
        data={"x": [row[GROUP]], "y": [row[RESPONSE]], "upper": [row["upper"]], "lower": [row["lower"]]}
    )
    p.add_layout(
        Whisker(
            base="x",
            upper="upper",
            lower="lower",
            source=grp_source,
            line_color=col,
            line_width=5,
            upper_head=TeeHead(size=40, line_color=col, line_width=5),
            lower_head=TeeHead(size=40, line_color=col, line_width=5),
        )
    )
    p.scatter(x="x", y="y", source=grp_source, size=28, color=col, line_color=PAGE_BG, line_width=2)

# Style — background and outline
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Title
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.align = "left"

# Axis labels
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"

# Tick labels
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Axis lines and ticks
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Subtle y-grid only
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.xgrid.grid_line_color = None

# Y-range from the data, padded so every error bar shows in full
y_pad = (df["upper"].max() - df["lower"].min()) * 0.15
p.y_range.start = df["lower"].min() - y_pad
p.y_range.end = df["upper"].max() + y_pad

# Save HTML (required interactive artifact)
output_file(f"plot-{THEME}.html", title="errorbar-basic · python · bokeh · anyplot.ai")
save(p)

# Screenshot with headless Chrome via Selenium — export_png uses chromedriver snap shim which fails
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
# Use CDP to set exact viewport dimensions (--window-size alone can be 100-150px short due to browser chrome)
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
