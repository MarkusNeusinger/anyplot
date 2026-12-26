"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os
import sys
import time
from pathlib import Path

import pandas as pd


# Remove script's own directory from sys.path to prevent self-shadowing
# (this file is named bokeh.py; without this, `import bokeh` would find itself)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, SingleIntervalTicker, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the dumbbell uses positions 1 and 2 (low, high)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TOWN = "Town"  # role: category
LOW = "Daily low"  # role: start_value
HIGH = "Daily high"  # role: end_value
CHANGE = "Change (°C)"  # role: extra
VALUE_LABEL = "Mean temperature in July (°C)"

# Data: replace this block with your own table, for example df = pd.read_csv("july.csv")
# Mean daily low and high in July for ten invented towns: narrow gaps at the coast, wide ones inland
df = pd.DataFrame(
    {
        TOWN: [
            "Saltmere",
            "Gullwick",
            "Tidemouth",
            "Cormorant Bay",
            "Marrowpoint",
            "Dustfield",
            "Ashgrove",
            "Pinecrest",
            "Stonebridge",
            "Hollowford",
        ],
        LOW: [16, 18, 19, 17, 20, 18, 14, 8, 12, 21],
        HIGH: [23, 25, 28, 23, 27, 36, 30, 24, 32, 35],
    }
)

# Plot
# Sort ascending by the high so the highest high sits on top
df[CHANGE] = df[HIGH] - df[LOW]
df = df.sort_values(HIGH, kind="stable").reset_index(drop=True)
df["label_text"] = df[CHANGE].map(lambda d: f"{d:+g} °C".replace("-", "−"))
falls = df[CHANGE] < 0

TITLE = "July Lows and Highs in Ten Towns · dumbbell-basic · python · bokeh · anyplot.ai"
DOT = 45
lo, hi = df[[LOW, HIGH]].min().min(), df[[LOW, HIGH]].max().max()
span = hi - lo
step = 5 * 10 ** math.floor(math.log10(max(span, 5) / 20))
x_start = math.floor((lo - 0.04 * max(span, 10)) / step) * step
x_end = math.ceil((hi + 0.10 * max(span, 10)) / step) * step
p = figure(
    width=3200,
    height=1800,
    y_range=list(df[TOWN]),
    x_range=(x_start, x_end),
    x_axis_label=VALUE_LABEL,
    y_axis_label=TOWN,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=100,
    min_border_top=40,
    min_border_right=40,
)

source = ColumnDataSource(df)

# One thin, subtle connecting segment per town
p.segment(x0=LOW, x1=HIGH, y0=TOWN, y1=TOWN, source=source, line_color=INK_SOFT, line_alpha=0.5, line_width=4)

# Dots: low = Imprint position 1, high = position 2; page-colored outline keeps them crisp
dots = [
    p.scatter(
        x=col,
        y=TOWN,
        source=source,
        size=DOT,
        fill_color=IMPRINT_PALETTE[i],
        line_color=PAGE_BG,
        line_width=3,
        legend_label=col,
    )
    for i, col in enumerate([LOW, HIGH])
]

# Change labels close beside the high dot: right of it when the value rises, left of it when it falls;
# the page-colored plate keeps grid lines out from behind the text
for rows, align, side in ((df[~falls], "left", 1), (df[falls], "right", -1)):
    p.add_layout(
        LabelSet(
            source=ColumnDataSource(rows),
            x=HIGH,
            y=TOWN,
            text="label_text",
            text_align=align,
            text_baseline="middle",
            text_font_size="30pt",
            text_color=INK,
            background_fill_color=PAGE_BG,
            background_fill_alpha=1.0,
            x_offset=side * (DOT / 2 + 12),
        )
    )

# Hover tooltip: town and both values at the size of the tick labels
p.add_tools(
    HoverTool(
        renderers=dots,
        tooltips=(
            "<div style='font-size:34pt;line-height:1.3'>"
            f"<b>@{{{TOWN}}}</b><br>"
            f"{LOW}: @{{{LOW}}}{{0.[0]}} °C<br>"
            f"{HIGH}: @{{{HIGH}}}{{0.[0]}} °C"
            "</div>"
        ),
    )
)

# Typography — canonical sizes for 3200×1800 per bokeh.md
title = Title(text=TITLE, text_font_size="50pt", text_color=INK, text_font_style="normal", align="center")

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_label_standoff = 18
p.yaxis.axis_label_standoff = 18
p.xaxis.ticker = SingleIntervalTicker(interval=step)

# Spines — keep x-axis, remove y-axis for a cleaner look
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid — subtle vertical guides only
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = None

# Legend
p.legend.orientation = "horizontal"
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 60
p.legend.glyph_width = 60
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 24
p.add_layout(p.legend[0], "above")

# Title above the legend, with a spacer above it: the title sits 40 px below the top edge
p.add_layout(title, "above")
p.add_layout(Title(text=" ", text_font_size="8pt"), "above")


# Save interactive HTML (required catalog artifact)
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path), title=TITLE)
save(p)

# Inject body background CSS to prevent thin border artifact in headless-Chrome screenshot
html_content = html_path.read_text()
body_style = f"<style>body{{margin:0;padding:0;background:{PAGE_BG};}}</style>"
html_content = html_content.replace("</head>", f"{body_style}\n</head>", 1)
html_path.write_text(html_content)

# Screenshot via headless Chrome — use CDP to set exact viewport to match figure dimensions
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
driver.get(f"file://{html_path.resolve()}")
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
