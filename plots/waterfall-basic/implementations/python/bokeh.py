"""anyplot.ai
waterfall-basic: Basic Waterfall Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, HoverTool, LabelSet, NumeralTickFormatter, Span
from bokeh.plotting import figure
from bokeh.transform import dodge, factor_cmap
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic Imprint picks: green for gains, red for losses, blue for the totals
POSITIVE = IMPRINT_PALETTE[0]
NEGATIVE = IMPRINT_PALETTE[4]
TOTAL = IMPRINT_PALETTE[2]

# Columns: set these to your table's column names
CATEGORY = "Financial Category"  # role: category
VALUE = "Amount ($)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("waterfall.csv")
# First row is the start total, the middle rows are changes, the last row is the end total
df = pd.DataFrame(
    {
        CATEGORY: [
            "Opening Balance",
            "Product Sales",
            "Services",
            "Refunds",
            "Operating Costs",
            "Marketing",
            "Closing Balance",
        ],
        VALUE: [150000, 50000, 35000, -8000, -75000, -22000, 130000],
    }
)

# Plot: reads only df and the constants above
n = len(df)
categories = df[CATEGORY].tolist()
is_total = [i == 0 or i == n - 1 for i in range(n)]
# Running total after each row; the end total bar shows where the changes landed
after = df[VALUE].iloc[: n - 1].cumsum().tolist()
after.append(after[-1])
before = [0.0] + after[:-1]

bar_bottoms = [0 if is_total[i] else min(before[i], after[i]) for i in range(n)]
bar_tops = [after[i] if is_total[i] else max(before[i], after[i]) for i in range(n)]
bar_types = ["Total" if is_total[i] else "Increase" if df[VALUE].iloc[i] >= 0 else "Decrease" for i in range(n)]


def money(v):
    return f"{'-' if v < 0 else ''}${abs(v):,.0f}"


# Every bar carries its running total; change bars add their delta on the line above
label_texts = [
    money(after[i])
    if is_total[i]
    else f"{'+' if df[VALUE].iloc[i] >= 0 else '-'}${abs(df[VALUE].iloc[i]):,.0f}\n= {money(after[i])}"
    for i in range(n)
]

max_value = max(bar_tops)
label_offset = max_value * 0.035

source = ColumnDataSource(
    data={
        "categories": categories,
        "bottom": bar_bottoms,
        "top": bar_tops,
        "type": bar_types,
        "label": label_texts,
        "label_y": [top + label_offset for top in bar_tops],
    }
)

# Connectors run at the running total from one bar's right edge to the next bar's left edge
BAR_WIDTH = 0.62
connector_source = ColumnDataSource(data={"from_cat": categories[:-1], "to_cat": categories[1:], "level": after[:-1]})

# Figure
p = figure(
    x_range=FactorRange(*categories, range_padding=0.08),
    width=3200,
    height=1800,
    title="waterfall-basic · python · bokeh · anyplot.ai",
    x_axis_label=CATEGORY,
    y_axis_label=VALUE,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=50,
)

# Bars colored by step type via a categorical color mapper — also drives
# an automatic legend so Increase/Decrease/Total read without guesswork
bars = p.vbar(
    x="categories",
    top="top",
    bottom="bottom",
    width=BAR_WIDTH,
    source=source,
    fill_color=factor_cmap("type", palette=[POSITIVE, NEGATIVE, TOTAL], factors=["Increase", "Decrease", "Total"]),
    line_color=PAGE_BG,
    line_width=3,
    legend_field="type",
)

p.add_tools(
    HoverTool(renderers=[bars], tooltips=[("Category", "@categories"), ("Type", "@type"), ("Amount", "@label")])
)

# Zero baseline for reference
p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=1.5, line_dash="dotted"))

# Dashed connectors linking each bar's cumulative edge to the next step
p.segment(
    x0=dodge("from_cat", BAR_WIDTH / 2, range=p.x_range),
    y0="level",
    x1=dodge("to_cat", -BAR_WIDTH / 2, range=p.x_range),
    y1="level",
    source=connector_source,
    line_color=INK_SOFT,
    line_width=5,
    line_dash=[18, 10],
)

# Value labels, batched from the shared source rather than looped Label() calls
p.add_layout(
    LabelSet(
        x="categories",
        y="label_y",
        text="label",
        source=source,
        text_font_size="28pt",
        text_align="center",
        text_baseline="bottom",
        text_color=INK,
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_orientation = 0.3
p.yaxis.formatter = NumeralTickFormatter(format="$0,0")

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_dash = [4, 4]

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # L-shaped frame — no closed rectangle border

p.legend.location = "top_right"
p.legend.orientation = "vertical"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 34
p.legend.glyph_width = 34
p.legend.spacing = 12
p.legend.padding = 14
p.legend.margin = 20

p.y_range.start = 0
p.y_range.end = max_value * 1.15

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 auto-resolves a working driver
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
# Headless Chrome's --window-size sets the OUTER window (phantom title-bar
# reserved even headless), so pin the viewport exactly via CDP instead.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
