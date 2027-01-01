""" anyplot.ai
bar-permutation-importance: Permutation Feature Importance Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LinearColorMapper, Range1d, Span, TeeHead, Whisker
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature
IMPORTANCE = "Mean decrease in model score"  # role: importance_mean
STD = "Std. deviation across shuffles"  # role: importance_std

# Data: replace this block with your own table, for example df = pd.read_csv("importance.csv")
df = pd.DataFrame(
    {
        FEATURE: [
            "Square Footage",
            "Number of Bedrooms",
            "Neighborhood Score",
            "Year Built",
            "Lot Size",
            "Distance to City Center",
            "Number of Bathrooms",
            "Garage Capacity",
            "School Rating",
            "Crime Index",
            "Property Tax Rate",
            "Previous Sale Price",
            "Days on Market",
            "Walk Score",
            "Public Transit Access",
        ],
        IMPORTANCE: [
            0.182,
            0.145,
            0.128,
            0.095,
            0.078,
            0.065,
            0.052,
            0.041,
            0.035,
            0.028,
            0.018,
            0.012,
            0.005,
            -0.003,
            -0.008,
        ],
        STD: [0.025, 0.022, 0.020, 0.018, 0.015, 0.014, 0.012, 0.011, 0.010, 0.009, 0.008, 0.007, 0.006, 0.005, 0.004],
    }
)

# Plot: reads only df and the constants above
# Ascending order: bokeh draws the first category at the bottom, so the largest lands on top
table = df.sort_values(IMPORTANCE, ascending=True).reset_index(drop=True)
table["upper"] = table[IMPORTANCE] + table[STD]
table["lower"] = table[IMPORTANCE] - table[STD]
source = ColumnDataSource(table)

# Imprint sequential ramp for marks (single polarity), sampled at 256 even steps
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


seq256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]
mapper = LinearColorMapper(palette=seq256, low=table[IMPORTANCE].min(), high=table[IMPORTANCE].max())

span = table["upper"].max() - table["lower"].min()
p = figure(
    x_range=Range1d(table["lower"].min() - span * 0.04, table["upper"].max() + span * 0.06),
    width=3200,
    height=1800,
    y_range=[str(f) for f in table[FEATURE]],
    x_axis_label=IMPORTANCE,
    title="bar-permutation-importance · python · bokeh · anyplot.ai",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=560,
    min_border_top=110,
    min_border_right=100,
)

p.hbar(
    y=FEATURE,
    right=IMPORTANCE,
    left=0,
    height=0.7,
    source=source,
    fill_color={"field": IMPORTANCE, "transform": mapper},
    line_color=INK_SOFT,
    line_width=2,
)

# Error bars: a page-colored edge layer below the ink layer, caps at both ends
CAP = 44
for color, width in ((PAGE_BG, 9), (INK, 4)):
    p.add_layout(
        Whisker(
            source=source,
            base=FEATURE,
            upper="upper",
            lower="lower",
            dimension="width",
            level="overlay",
            line_color=color,
            line_width=width,
            upper_head=TeeHead(size=CAP, line_color=color, line_width=width),
            lower_head=TeeHead(size=CAP, line_color=color, line_width=width),
        )
    )

# Zero reference line over the full height of the plot area
p.add_layout(Span(location=0, dimension="height", level="overlay", line_color=INK, line_width=3, line_dash="dashed"))

p.add_tools(
    HoverTool(
        tooltips=(
            f'<div style="font-size:34pt;color:{INK};background:{PAGE_BG};padding:10px 14px;margin:-5px -10px;">'
            f"<div><b>{FEATURE}:</b> @{{{FEATURE}}}</div>"
            f"<div><b>{IMPORTANCE}:</b> @{{{IMPORTANCE}}}{{0.000}}</div>"
            f"<div><b>{STD}:</b> @{{{STD}}}{{0.000}}</div>"
            "</div>"
        )
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "bold"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = None
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = None
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML + PNG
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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
