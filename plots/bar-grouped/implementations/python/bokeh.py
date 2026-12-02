"""anyplot.ai
bar-grouped: Grouped Bar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, Legend, LegendItem
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette (first series is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT_LINE = "Product line"  # role: group
REVENUE = "Revenue ($ Thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 3,
        PRODUCT_LINE: ["Electronics"] * 4 + ["Clothing"] * 4 + ["Home & Garden"] * 4,
        REVENUE: [245, 278, 312, 385, 180, 165, 210, 295, 125, 198, 245, 178],
    }
)

# Plot: reads only df and the constants above
categories = list(df[QUARTER].unique())
groups = list(df[PRODUCT_LINE].unique())

# Nested (category, group) factors for the grouped categorical axis, in the data's order
table = df.pivot_table(index=QUARTER, columns=PRODUCT_LINE, values=REVENUE, sort=False)
x = [(cat, group) for cat in categories for group in groups]
values = [float(table.loc[cat, group]) for cat, group in x]
bar_colors = [IMPRINT_PALETTE[groups.index(group)] for _cat, group in x]

# Highlight the single largest bar so the peak reads as a focal point
peak_i = max(range(len(values)), key=lambda i: values[i])
peak_factor = x[peak_i]
peak_value = values[peak_i]

source = ColumnDataSource(
    data={
        "x": x,
        "values": values,
        "color": bar_colors,
        "line_color": [INK if i == peak_i else PAGE_BG for i in range(len(x))],
        "line_width": [4 if i == peak_i else 2 for i in range(len(x))],
    }
)

title = "Quarterly Revenue by Product · bar-grouped · python · bokeh · anyplot.ai"

p = figure(
    x_range=FactorRange(*x, group_padding=0.4, factor_padding=0.08),
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px above the canvas
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

bars = p.vbar(
    x="x", top="values", width=0.82, source=source, fill_color="color", line_color="line_color", line_width="line_width"
)

# Value labels on top of every bar
source.data["label_y"] = [value + 8 for value in values]
source.data["label"] = [f"${value:g}K" for value in values]
source.data["label_size"] = ["28pt" if i == peak_i else "24pt" for i in range(len(x))]
source.data["label_style"] = ["bold" if i == peak_i else "normal" for i in range(len(x))]
p.text(
    x="x",
    y="label_y",
    text="label",
    source=source,
    text_align="center",
    text_baseline="bottom",
    text_font_size="label_size",
    text_font_style="label_style",
    text_color=INK,
)

# Callout marking the peak quarter as the focal point of the chart
p.text(
    x=[peak_factor],
    y=[peak_value + 60],
    text=["Peak quarter"],
    text_align="center",
    text_baseline="bottom",
    text_font_size="20pt",
    text_font_style="bold",
    text_color=IMPRINT_PALETTE[0],
)

# Title styling
p.title.text_font_size = "50pt"
p.title.text_color = INK

# X-axis styling — the leaf-level tick labels (Electronics/Clothing/Home &
# Garden repeated under every bar) are redundant with the legend and collide
# at this canvas width, so hide them and show only the Q1-Q4 group labels.
p.xaxis.axis_label = QUARTER
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "0pt"
p.xaxis.group_text_font_size = "34pt"
p.xaxis.group_text_color = INK_SOFT
p.xaxis.group_label_orientation = "horizontal"
p.xaxis.separator_line_color = INK_SOFT
p.xaxis.separator_line_alpha = 0.3

# Y-axis styling
p.yaxis.axis_label = REVENUE
p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_label_text_color = INK

# Grid styling — y-axis only, subtle
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Background and L-shaped frame (drop the boxed outline, keep left/bottom axis lines)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Legend with correct color swatch for each group (indices 0-2 are the three
# bars of the first category, one per group, in canonical order)
legend_items = [LegendItem(label=str(group), renderers=[bars], index=i) for i, group in enumerate(groups)]
legend = Legend(items=legend_items, title=PRODUCT_LINE, location="top_right", orientation="vertical")
legend.title_text_font_size = "34pt"
legend.title_text_color = INK
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 1.0
legend.border_line_color = INK_SOFT
legend.glyph_height = 34
legend.glyph_width = 34
legend.spacing = 18
legend.padding = 20
p.add_layout(legend)

# Y-axis range with headroom for the value labels and the peak callout
p.y_range.start = 0
p.y_range.end = max(values) * 1.32

# Save HTML output (required catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium) — bokeh.io.export_png is unreliable
# in this environment, see prompts/library/bokeh.md.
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
# Pin the viewport exactly via CDP — headless Chrome's --window-size sets the
# OUTER window and still reserves a phantom title-bar height even headless.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
