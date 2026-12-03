""" anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-03
"""

import os
import sys
import time
from pathlib import Path


# Workaround: Remove current directory from import path to avoid circular import
# when the file bokeh.py conflicts with the bokeh package name
original_path = sys.path.copy()
sys.path = [p for p in sys.path if p != "" and not (os.path.isfile(os.path.join(p, "bokeh.py")) if p else False)]

try:
    import pandas as pd
    from bokeh.io import output_file, save
    from bokeh.models import ColumnDataSource, FixedTicker, LabelSet
    from bokeh.plotting import figure
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
finally:
    sys.path = original_path

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first series is always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_LABEL_SHARE = 10  # segments below this share (%) stay unlabeled
BAR_WIDTH = 0.6
LABEL_LIGHT_BELOW = 125  # fills with a luma below this get white labels, lighter fills get dark ones

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
BRAND = "Brand"  # role: component
SHARE = "Market Share (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("market_share.csv")
quarters = ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024", "Q1 2025"]
shares = {
    "Apple": [17, 16, 17, 23, 18],
    "Samsung": [20, 19, 19, 16, 19],
    "Xiaomi": [14, 15, 14, 13, 14],
    "Others": [49, 50, 50, 48, 49],
}
df = pd.DataFrame(
    {
        QUARTER: [q for _ in shares for q in quarters],
        BRAND: [brand for brand, values in shares.items() for _ in values],
        SHARE: [v for values in shares.values() for v in values],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUARTER, columns=BRAND, values=SHARE, sort=False)
categories = list(table.index)
components = list(table.columns)
percent = table.div(table.sum(axis=1), axis=0) * 100
tops = percent.cumsum(axis=1)
bottoms = tops - percent

# Numeric x positions (not a categorical FactorRange) so the flow ribbons
# below can interpolate between bar edges with real coordinates.
x_positions = list(range(len(categories)))

# `width`/`height` are the TOTAL canvas; min_border_* reserves room for the
# 34-42pt tick/axis-label stack so nothing clips at the edges.
p = figure(
    width=3200,
    height=1800,
    x_range=(-0.5, len(categories) - 0.5),
    y_range=(0, 100),
    title="bar-stacked-percent · python · bokeh · anyplot.ai",
    x_axis_label=QUARTER,
    y_axis_label=SHARE,
    toolbar_location=None,  # default toolbar shrinks the saved PNG below target height
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=180,
)
p.xaxis.ticker = FixedTicker(ticks=x_positions)
p.xaxis.major_label_overrides = dict(zip(x_positions, categories, strict=True))

# Flow ribbons between adjacent bars: a low-alpha patch tracing each
# component's segment boundary from one bar's right edge to the next bar's
# left edge. Drawn before the bars so they only show in the inter-bar gaps.
for i, comp in enumerate(components):
    for j in range(len(categories) - 1):
        left_x = x_positions[j] + BAR_WIDTH / 2
        right_x = x_positions[j + 1] - BAR_WIDTH / 2
        p.patch(
            x=[left_x, right_x, right_x, left_x],
            y=[bottoms[comp].iloc[j], bottoms[comp].iloc[j + 1], tops[comp].iloc[j + 1], tops[comp].iloc[j]],
            fill_color=IMPRINT_PALETTE[i],
            fill_alpha=0.18,
            line_color=None,
        )

# Stacked bars
for i, comp in enumerate(components):
    source = ColumnDataSource(
        data={"x": x_positions, "top": tops[comp].tolist(), "bottom": bottoms[comp].tolist(), "value": percent[comp]}
    )
    p.vbar(
        x="x",
        top="top",
        bottom="bottom",
        source=source,
        width=BAR_WIDTH,
        color=IMPRINT_PALETTE[i],
        legend_label=str(comp),
        line_color=PAGE_BG,
        line_width=3,
    )

# Move the auto-built legend into a dedicated right column so it never
# overlaps the rightmost bar's segment labels.
p.add_layout(p.legend[0], "right")

# Percentage labels inside each segment
for i, comp in enumerate(components):
    values = percent[comp].tolist()
    mids = ((bottoms[comp] + tops[comp]) / 2).tolist()
    fill = IMPRINT_PALETTE[i]
    fill_luma = sum(w * int(fill[k : k + 2], 16) for w, k in zip((0.299, 0.587, 0.114), (1, 3, 5), strict=True))
    labels = [f"{v:.0f}%" if v >= MIN_LABEL_SHARE else "" for v in values]
    label_source = ColumnDataSource(data={"x": x_positions, "y": mids, "text": labels})
    p.add_layout(
        LabelSet(
            x="x",
            y="y",
            text="text",
            source=label_source,
            text_align="center",
            text_baseline="middle",
            text_font_size="30pt",
            text_color="white" if fill_luma < LABEL_LIGHT_BELOW else "#1A1A17",  # follows the fill, same in both themes
            text_font_style="bold",
        )
    )

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.legend.title = BRAND
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = None
p.legend.glyph_width = 40
p.legend.glyph_height = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 60  # clear space between the legend panel and the canvas edge

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
