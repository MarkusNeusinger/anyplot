""" anyplot.ai
bar-basic: Basic Bar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-11-29
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, NumeralTickFormatter
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single bar color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
REVENUE = "Quarterly Revenue ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering", "Marketing", "Sales", "Support", "Design", "Operations"],
        REVENUE: [38200, 21500, 45800, 14300, 27600, 19100],
    }
)

# Plot: reads only df and the constants above
table = df.sort_values(REVENUE, ascending=False, ignore_index=True)
table["label"] = [f"${v / 1000:.1f}K" for v in table[REVENUE]]
# The top-ranked bar is fully saturated as the focal point, the others are muted
table["alpha"] = [1.0 if v == table[REVENUE].max() else 0.55 for v in table[REVENUE]]
source = ColumnDataSource(table)

title = "bar-basic · python · bokeh · anyplot.ai"

# HoverTool for the interactive HTML (the PNG has no toolbar)
hover = HoverTool(tooltips=[(DEPARTMENT, f"@{{{DEPARTMENT}}}"), ("Revenue", f"@{{{REVENUE}}}{{$0,0}}")])

p = figure(
    x_range=list(table[DEPARTMENT]),
    width=3200,
    height=1800,
    title=title,
    x_axis_label=DEPARTMENT,
    y_axis_label=REVENUE,
    toolbar_location=None,
    tools=[hover],
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

p.vbar(
    x=DEPARTMENT,
    top=REVENUE,
    source=source,
    width=0.7,
    color=IMPRINT_PALETTE[0],
    alpha="alpha",
    line_color=PAGE_BG,
    line_width=2,
)

# Value labels above the bars
p.add_layout(
    LabelSet(
        x=DEPARTMENT,
        y=REVENUE,
        text="label",
        level="glyph",
        y_offset=10,
        source=source,
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="center",
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.yaxis.formatter = NumeralTickFormatter(format="$0,0")
p.y_range.start = 0
p.y_range.end = table[REVENUE].max() * 1.18

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save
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
# Pin the viewport exactly: the headless window reserves a phantom title bar
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
