"""anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _this_dir)]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, HoverTool, Label, LabelSet, Span
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: low scenario takes position 1, high scenario position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW_VALUE = "Low scenario NPV ($M)"  # role: low_value
HIGH_VALUE = "High scenario NPV ($M)"  # role: high_value
BASE_VALUE = "Base case NPV ($M)"  # role: base_value

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
# NPV sensitivity of a renewable energy project, one parameter varied at a time
df = pd.DataFrame(
    {
        PARAMETER: [
            "Electricity Price ($/MWh)",
            "Discount Rate (%)",
            "Construction Cost ($M)",
            "Capacity Factor (%)",
            "Equipment Lifetime (yrs)",
            "O&M Cost ($/MWh)",
            "Tax Credit Rate (%)",
            "Inflation Rate (%)",
            "Salvage Value ($M)",
            "Insurance Cost ($M/yr)",
        ],
        LOW_VALUE: [5.8, 16.8, 15.8, 8.0, 10.5, 13.8, 10.6, 11.0, 11.8, 13.4],
        HIGH_VALUE: [19.5, 7.5, 8.9, 17.2, 14.3, 10.8, 14.0, 13.5, 13.2, 11.7],
        BASE_VALUE: [12.5] * 10,
    }
)

# Plot: reads only df and the constants above
RANGE = "Range"
LEFT, RIGHT, ALPHA = "left", "right", "alpha"

base = df[BASE_VALUE].iloc[0]
bars = df.dropna().copy()
bars[RANGE] = (bars[HIGH_VALUE] - bars[LOW_VALUE]).abs()
bars = bars.sort_values(RANGE).reset_index(drop=True)
n = len(bars)
parameters = list(bars[PARAMETER])

# Bar extents run from the base case to each scenario's result, on whichever side it falls
bars["low_" + LEFT] = bars[LOW_VALUE].clip(upper=base)
bars["low_" + RIGHT] = bars[LOW_VALUE].clip(lower=base)
bars["high_" + LEFT] = bars[HIGH_VALUE].clip(upper=base)
bars["high_" + RIGHT] = bars[HIGH_VALUE].clip(lower=base)

# Alpha gradient: more opaque for higher-influence (wider) bars
bars[ALPHA] = 0.5 + 0.5 * np.arange(n) / max(n - 1, 1)
bars["low_text"] = [f"${v:.1f}M" for v in bars[LOW_VALUE]]
bars["high_text"] = [f"${v:.1f}M" for v in bars[HIGH_VALUE]]
bars["range_text"] = [f"${v:.1f}M" for v in bars[RANGE]]

source = ColumnDataSource(bars)

# Axis limits come from the data, padded for the value labels at the bar ends
x_min = bars[[LOW_VALUE, HIGH_VALUE]].min().min()
x_max = bars[[LOW_VALUE, HIGH_VALUE]].max().max()
pad = 0.2 * (x_max - x_min)

title = "NPV Sensitivity · bar-tornado-sensitivity · python · bokeh · anyplot.ai"
title_fontsize = max(34, round(50 * 67 / len(title)))

p = figure(
    width=3200,
    height=1800,
    y_range=FactorRange(*parameters, range_padding=0.7, range_padding_units="absolute"),
    x_range=(min(x_min, base) - pad, max(x_max, base) + pad),
    title=title,
    x_axis_label="Net Present Value ($M)",
    toolbar_location=None,  # the toolbar would shrink the canvas height
    min_border_bottom=160,
    min_border_left=620,  # room for the long parameter names
    min_border_top=110,
    min_border_right=60,
)

p.hbar(
    y=PARAMETER,
    left="low_" + LEFT,
    right="low_" + RIGHT,
    height=0.6,
    color=IMPRINT_PALETTE[0],
    alpha=ALPHA,
    source=source,
    line_color=IMPRINT_PALETTE[0],
    line_width=0.5,
)
p.hbar(
    y=PARAMETER,
    left="high_" + LEFT,
    right="high_" + RIGHT,
    height=0.6,
    color=IMPRINT_PALETTE[1],
    alpha=ALPHA,
    source=source,
    line_color=IMPRINT_PALETTE[1],
    line_width=0.5,
)

# Legend keys at full opacity: zero-width, outline-free bars with constant alpha stand in for the faded bars
for color, label in ((IMPRINT_PALETTE[0], "Low Scenario"), (IMPRINT_PALETTE[1], "High Scenario")):
    p.hbar(y=[parameters[0]], left=[base], right=[base], height=0.6, fill_color=color, line_alpha=0, legend_label=label)

# Value labels at the bar ends: low scenario outside the left end, high outside the right
# (a low result above the base case sits on the right, so the side follows the value)
for value_col, text_col in ((LOW_VALUE, "low_text"), (HIGH_VALUE, "high_text")):
    on_right = bars[value_col] > base
    for rows, align, offset in ((bars[on_right], "left", 10), (bars[~on_right], "right", -10)):
        if rows.empty:
            continue
        p.add_layout(
            LabelSet(
                x=value_col,
                y=PARAMETER,
                text=text_col,
                source=ColumnDataSource(rows),
                text_font_size="22pt",
                text_color=INK_SOFT,
                text_align=align,
                text_baseline="middle",
                x_offset=offset,
            )
        )

# Base case reference line and its label in the headroom above the top bar
p.add_layout(Span(location=base, dimension="height", line_color=INK, line_width=2.5))
p.add_layout(
    Label(
        x=base,
        y=n,
        text=f"Base: ${base:g}M",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="bold",
        text_align="left",
        text_baseline="bottom",
        x_offset=14,
        y_units="data",
    )
)

p.add_tools(
    HoverTool(
        tooltips=[
            (PARAMETER, f"@{{{PARAMETER}}}"),
            ("Low NPV", "@low_text"),
            ("High NPV", "@high_text"),
            ("Impact Range", "@range_text"),
        ]
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = f"{title_fontsize}pt"
p.title.text_color = INK
p.title.text_font_style = "normal"

p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None

p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = None
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.0

p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.location = "bottom_left"
p.legend.padding = 20
p.legend.margin = 20
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome; the CDP override pins the viewport exactly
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
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Pin to exactly 3200×1800 in case of sub-pixel rounding
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = Image.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
