""" anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, all eight positions in canonical order (first series is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LINE_DASHES = ["solid", "solid", "dashed", "dotted"]  # varied styles as a second cue next to color

# Columns
MONTH = "Month"  # role: x
SALES = ["Electronics", "Clothing", "Furniture", "Groceries"]  # role: y
SALES_LABEL = "Sales (thousands $)"  # role: extra
PRODUCT = "Product line"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
rng = np.random.RandomState(42)
months = np.arange(1, 13)
month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
df = pd.DataFrame(
    {
        MONTH: month_labels,
        SALES[0]: 45 + np.cumsum(rng.randn(12) * 3) + months * 2,
        SALES[1]: 35 + np.cumsum(rng.randn(12) * 2.5) + np.sin(months * np.pi / 6) * 8,
        SALES[2]: 25 + np.cumsum(rng.randn(12) * 2) + months * 0.5,
        SALES[3]: 55 + np.cumsum(rng.randn(12) * 1.5),
    }
)

# Plot
months_in_order = list(df[MONTH])

# The line that closes the period highest is the focal series: full opacity,
# thicker line and an end-of-line value label; the others recede slightly.
end_row = df[SALES].dropna(how="all").iloc[-1]
focal_series = end_row.idxmax()
end_month = df.loc[end_row.name, MONTH]

# Figure: 3200x1800 landscape canvas (see prompts/library/bokeh.md "Canvas, hard rule")
title = "line-multi · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=months_in_order,
    x_axis_label=MONTH,
    y_axis_label=SALES_LABEL,
    toolbar_location=None,  # avoids the ~30-50px toolbar padding that shrinks the PNG
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

source = ColumnDataSource(df)
for i, name in enumerate(SALES):
    is_focal = name == focal_series
    color = IMPRINT_PALETTE[i]

    p.line(
        x=MONTH,
        y=name,
        source=source,
        line_width=4.5 if is_focal else 3,
        line_color=color,
        line_dash=LINE_DASHES[i % len(LINE_DASHES)],
        line_alpha=1.0 if is_focal else 0.75,
        legend_label=str(name),
    )
    scatter = p.scatter(
        x=MONTH,
        y=name,
        source=source,
        name=name,
        size=20 if is_focal else 15,
        color=color,
        alpha=1.0 if is_focal else 0.75,
    )
    # "$name" is the series (the glyph's name), "@$name" its value in the hovered row
    p.add_tools(
        HoverTool(
            renderers=[scatter],
            tooltips=[(PRODUCT, "$name"), (MONTH, f"@{{{MONTH}}}"), (SALES_LABEL, "$@$name{0,0.0}k")],
        )
    )

# End-of-line value label above the focal series' last marker
focal_end = ColumnDataSource(
    {"x": [end_month], "y": [end_row[focal_series]], "label": [f"${end_row[focal_series]:.0f}k"]}
)
p.text(
    x="x",
    y="y",
    text="label",
    source=focal_end,
    text_font_size="30pt",
    text_font_style="bold",
    text_color=IMPRINT_PALETTE[SALES.index(focal_series)],
    text_align="right",
    text_baseline="bottom",
    x_offset=10,
    y_offset=-26,
)

# Legend: inside the plot frame, click a label to hide that series
p.legend.location = "top_left"
p.legend.click_policy = "hide"
p.legend.label_text_font_size = "34pt"
p.legend.title = PRODUCT
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.glyph_height = 36
p.legend.glyph_width = 36
p.legend.spacing = 14
p.legend.padding = 24
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.9
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

# Title styling
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK

# Axis label styling
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Axis and grid styling
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Background — no outer frame, for a cleaner, more minimal look
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Generous breathing room around the data
p.y_range.range_padding = 0.12
p.x_range.range_padding = 0.04

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 auto-resolves a working driver.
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves
# a phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
