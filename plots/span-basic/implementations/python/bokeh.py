"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
START = "start"  # role: start
END = "end"  # role: end
DIRECTION = "direction"  # role: direction
LABEL = "label"  # role: extra
MONTH = "Month"  # role: extra
REVENUE = "Revenue (thousands $)"  # role: extra

# Constants
KINDS = ("vertical", "horizontal")  # span directions; the first one stands in for an unknown direction
SPAN_COLORS = {"vertical": "#4467A3", "horizontal": "#DDCC77"}  # Imprint blue and the amber threshold anchor
SPAN_ALPHAS = {"vertical": 0.25, "horizontal": 0.22}  # inside the spec's 0.2-0.3 range

# Data: monthly revenue over 2 years (rows without a direction) and the spans highlighting key periods
np.random.seed(42)
months = np.arange(1, 25)
base_revenue = (
    100
    + np.linspace(0, 50, 24)
    + 15 * np.sin(np.linspace(0, 4 * np.pi, 24))
    + 30 * np.exp(-(((months - 11) / 1.5) ** 2))
)
revenue = base_revenue + np.random.randn(24) * 8
df = pd.concat(
    [
        pd.DataFrame({MONTH: months, REVENUE: revenue}),
        pd.DataFrame(
            {
                START: [10, 122],
                END: [12, 135],
                DIRECTION: ["vertical", "horizontal"],
                LABEL: ["Q4 Peak", "Target Range"],
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
series = df.dropna(subset=[MONTH])
spans = df.dropna(subset=[DIRECTION])
source = ColumnDataSource(series)

# Create figure (3200 x 1800 px, Step 0 canonical canvas)
p = figure(
    width=3200,
    height=1800,
    title="span-basic · python · bokeh · anyplot.ai",
    x_axis_label=MONTH,
    y_axis_label=REVENUE,
    toolbar_location=None,  # bokeh's default toolbar adds ~30-50px, shrinking the saved PNG
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Spans: one BoxAnnotation per row
for _, span in spans.iterrows():
    kind = span[DIRECTION] if span[DIRECTION] in KINDS else KINDS[0]
    # a vertical span bounds x only, a horizontal one bounds y only
    left, right, bottom, top = {
        "vertical": (span[START], span[END], None, None),
        "horizontal": (None, None, span[START], span[END]),
    }[kind]
    color = SPAN_COLORS[kind]
    p.add_layout(
        BoxAnnotation(
            left=left,
            right=right,
            bottom=bottom,
            top=top,
            fill_alpha=SPAN_ALPHAS[kind],
            fill_color=color,
            line_color=color,
            line_width=2,
            line_alpha=0.5,
        )
    )
    # Label inside the span's own region, in an empty stretch clear of the line
    x, y = {
        "vertical": (span[START] + 0.2, series[REVENUE].min() * 1.01),
        "horizontal": (series[MONTH].min() + 5.5, span[START] + 5),
    }[kind]
    # INK keeps full contrast against either theme, independent of the span's tint
    p.add_layout(Label(x=x, y=y, text=span[LABEL], text_font_size="28pt", text_color=INK, text_font_style="bold"))

# Plot line with markers (Imprint palette position 1)
p.line(x=MONTH, y=REVENUE, source=source, line_width=4, line_color=BRAND)
p.scatter(x=MONTH, y=REVENUE, source=source, size=16, fill_color=BRAND, line_color=PAGE_BG, line_width=2)

# HoverTool: interactive tooltips in the HTML output
p.add_tools(HoverTool(tooltips=[(MONTH, f"@{{{MONTH}}}"), (REVENUE, f"@{{{REVENUE}}}{{0.1}}")]))

# Apply theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # remove box border; L-shaped spines via xaxis/yaxis lines only

p.title.text_color = INK
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None  # y-only grid preferred for line charts
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Save — write the interactive HTML, then screenshot it with headless Chrome
# (bokeh.io.export_png is unreliable in this environment's chromedriver setup)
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
