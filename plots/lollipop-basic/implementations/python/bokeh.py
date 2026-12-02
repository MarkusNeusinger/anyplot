"""anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import sys


# This file is named bokeh.py; without this fix Python would import itself
# instead of the installed bokeh package when run directly.
if sys.path and sys.path[0] not in ("", None):
    sys.path.append(sys.path.pop(0))

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Imprint palette + theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
SERVICE = "Cloud Service"  # role: category
SPEND = "Monthly Spend (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("spend.csv")
df = pd.DataFrame(
    {
        SERVICE: [
            "Compute",
            "Storage",
            "Networking",
            "Database",
            "Security",
            "Analytics",
            "AI / ML",
            "IoT",
            "DevOps",
            "Monitoring",
        ],
        SPEND: [94200, 67500, 48300, 38800, 28400, 22100, 18700, 12900, 9600, 6800],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values(SPEND, ascending=False, kind="stable").reset_index(drop=True)
df["baseline"] = 0
df["label"] = [f"${int(v / 1000 + 0.5)}K" for v in df[SPEND]]
source = ColumnDataSource(df)

p = figure(
    width=3200,
    height=1800,
    x_range=list(df[SERVICE]),
    y_range=Range1d(0, df[SPEND].max() * 1.15),
    title="lollipop-basic · python · bokeh · anyplot.ai",
    x_axis_label=SERVICE,
    y_axis_label=SPEND,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)

# Stems
p.segment(x0=SERVICE, y0="baseline", x1=SERVICE, y1=SPEND, source=source, line_width=4, color=BRAND)

# Markers
p.scatter(x=SERVICE, y=SPEND, source=source, size=42, color=BRAND, line_color=PAGE_BG, line_width=3)

# Value labels above each marker
p.text(
    x=SERVICE,
    y=SPEND,
    text="label",
    source=source,
    text_font_size="24pt",
    text_align="center",
    text_baseline="bottom",
    text_color=INK_SOFT,
    y_offset=-34,
)

# Title
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

# Axis label sizes
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Axis label colors
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Axis line and tick colors
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_label_orientation = 0.5

# Grid — y-axis only, subtle
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Background and chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # L-spine only: x/y axis_line_color handle bottom+left

# Y-axis tick format
p.yaxis.formatter = NumeralTickFormatter(format="$0,0")

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome; the viewport is pinned exactly via CDP.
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
