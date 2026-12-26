"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import sys
import time
from pathlib import Path


# Remove local directory from sys.path to avoid importing local bokeh.py
sys.path = [p for p in sys.path if not p.startswith(str(Path(__file__).parent))]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bokeh.io import output_file, save  # noqa: E402
from bokeh.models import ColumnDataSource, HoverTool, Span  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.chrome.options import Options  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 0  # no difference between visitors with and without a guide (mean difference)
Z_95 = 1.96  # normal quantile of a 95 % confidence interval
POOLED = "Pooled estimate"
TITLE = "Time Spent with an Audio Guide · forest-basic · python · bokeh · anyplot.ai"
MAX_SIDE = 78  # side in px of the marker with the largest weight; area follows weight

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Mean difference in time spent (minutes, 95% CI)"  # role: effect_size
CI_LOWER = "CI lower (minutes)"  # role: ci_lower
CI_UPPER = "CI upper (minutes)"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
df = pd.DataFrame(
    {
        STUDY: [
            "Dunmere 2022",
            "Corvale 2019",
            "Lunden 2009",
            "Harrowgate 2017",
            "Tarnholm 2020",
            "Pellham 2014",
            "Brisley 2015",
            "Wexby 2012",
            "Ashgrove 2023",
            "Fenmoor 2011",
            "Quillmoor 2016",
        ],
        EFFECT: [5.2, 4.3, 6.1, 3.6, 7.0, 4.8, 8.3, 2.9, 1.4, 10.4, 5.9],
    }
)
width = pd.Series([1.8, 2.0, 2.4, 2.8, 3.2, 3.6, 4.2, 4.8, 5.4, 6.2, 7.2])  # full interval widths in minutes
df[CI_LOWER] = df[EFFECT] - width / 2
df[CI_UPPER] = df[EFFECT] + width / 2

# Plot: reads only df and the constants above
# Inverse-variance weights (percent) and the fixed-effect pooled estimate, from the study intervals
se = (df[CI_UPPER] - df[CI_LOWER]) / (2 * Z_95)
inv_var = 1 / se**2
df[WEIGHT] = 100 * inv_var / inv_var.sum()
pooled_effect = float((df[EFFECT] * inv_var).sum() / inv_var.sum())
pooled_se = float(1 / np.sqrt(inv_var.sum()))
pooled_lower = pooled_effect - Z_95 * pooled_se
pooled_upper = pooled_effect + Z_95 * pooled_se
pooled_y = 0

n = len(df)
studies = df.sort_values(WEIGHT, ascending=False).reset_index(drop=True)  # largest weight on top
studies["y"] = np.arange(n, 0, -1)  # pooled row below the last
studies["cap_low"] = studies["y"] - 0.17
studies["cap_high"] = studies["y"] + 0.17
studies["size"] = MAX_SIDE * np.sqrt(studies[WEIGHT] / studies[WEIGHT].max())  # square side: area ~ weight
for col in (EFFECT, CI_LOWER, CI_UPPER, WEIGHT):
    studies[f"{col} text"] = studies[col].round(1).astype(str)

x_low = min(df[CI_LOWER].min(), NULL_EFFECT)
x_high = max(df[CI_UPPER].max(), NULL_EFFECT)
pad = (x_high - x_low) * 0.05

title_size = round(50 * min(1.0, 67 / len(TITLE)))

p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=EFFECT,
    x_range=(x_low - pad, x_high + pad),
    y_range=(-0.9, n + 0.7),
    tools="pan,wheel_zoom,reset",
    toolbar_location=None,
    min_border_left=520,
    min_border_bottom=160,
    min_border_top=110,
    min_border_right=60,
)

# Null effect reference line through every row
p.add_layout(Span(location=NULL_EFFECT, dimension="height", line_color=INK_SOFT, line_width=4, line_dash="dashed"))

source = ColumnDataSource(studies)

# Confidence intervals with end caps
p.segment(x0=CI_LOWER, x1=CI_UPPER, y0="y", y1="y", source=source, line_width=5, line_color=IMPRINT_PALETTE[0])
for bound in (CI_LOWER, CI_UPPER):
    p.segment(
        x0=bound, x1=bound, y0="cap_low", y1="cap_high", source=source,
        line_width=4, line_color=IMPRINT_PALETTE[0],
    )  # fmt: skip

# Study markers: square side from the weight's square root, so the area follows the weight
markers = p.scatter(
    x=EFFECT, y="y", source=source, size="size", marker="square", color=IMPRINT_PALETTE[0], line_width=0
)

# Pooled estimate: diamond in its own row, tips at the pooled interval bounds
pooled_source = ColumnDataSource(
    {
        "xs": [[pooled_lower, pooled_effect, pooled_upper, pooled_effect]],
        "ys": [[pooled_y, pooled_y + 0.32, pooled_y, pooled_y - 0.32]],
        STUDY: [POOLED],
        f"{EFFECT} text": [f"{pooled_effect:.1f}"],
        f"{CI_LOWER} text": [f"{pooled_lower:.1f}"],
        f"{CI_UPPER} text": [f"{pooled_upper:.1f}"],
    }
)
diamond = p.patches(xs="xs", ys="ys", source=pooled_source, fill_color=IMPRINT_PALETTE[1], line_color=INK, line_width=3)

# Hover on every row and on the diamond: name, mean difference and interval, as large as the row names
hover_html = (
    '<div style="font-size:34pt; padding:8px 14px;">'
    f"<b>@{{{STUDY}}}</b><br>"
    f"@{{{EFFECT} text}} minutes<br>"
    f"95% CI: @{{{CI_LOWER} text}} to @{{{CI_UPPER} text}}"
    "</div>"
)
p.add_tools(HoverTool(renderers=[markers, diamond], tooltips=hover_html))

# Row labels on the y axis
p.yaxis.ticker = [*studies["y"], pooled_y]
p.yaxis.major_label_overrides = {int(y): str(s) for y, s in zip(studies["y"], studies[STUDY], strict=True)} | {
    pooled_y: POOLED
}
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.yaxis.axis_line_color = None

# Style
p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
