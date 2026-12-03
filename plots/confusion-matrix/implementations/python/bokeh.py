"""anyplot.ai
confusion-matrix: Confusion Matrix Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, LabelSet, LinearColorMapper
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled cells (style guide, "Continuous Data"), (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
SEQ_RAMP = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your labels
TRUE_LABEL = "True Label"  # role: true_labels
PRED_LABEL = "Predicted Label"  # role: predicted_labels
COUNT = "Count"  # role: extra

# Data: replace this block with your own matrix, for example df = pd.crosstab(y_true, y_pred)
# Sentiment classifier results: rows are the true class, columns the predicted class
class_names = ["Negative", "Neutral", "Positive", "Very Positive"]
df = pd.DataFrame(
    [
        [142, 23, 8, 2],  # Negative: mostly correct, some confused with Neutral
        [18, 98, 31, 5],  # Neutral: often confused with adjacent classes
        [5, 28, 156, 24],  # Positive: good accuracy, some confusion with Neutral/Very Positive
        [1, 4, 19, 86],  # Very Positive: smaller class, good precision
    ],
    index=pd.Index(class_names, name=TRUE_LABEL),
    columns=pd.Index(class_names, name=PRED_LABEL),
)

# Plot: reads only df and the constants above
df = df.astype(float)
df.index = df.index.map(str)
df.columns = df.columns.map(str)
top = float(np.nanmax(df.to_numpy()))
long = df.rename_axis(index=TRUE_LABEL, columns=PRED_LABEL).stack().dropna().rename(COUNT).reset_index()
long["text"] = long[COUNT].map(lambda v: f"{v:.0f}")
mapper = LinearColorMapper(palette=SEQ_RAMP, low=0, high=top)


# Cell ink by WCAG contrast: white or the dark ink, whichever contrasts more with the cell's fill
rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in SEQ_RAMP]) / 255
fill_lum = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722] + 0.05
fill_lum = fill_lum[(long[COUNT] / top * 255).round().astype(int)]
DARK_INK_LUM = 0.0103 + 0.05  # relative luminance of #1A1A17, plus the WCAG offset
long["text_color"] = np.where(1.05 / fill_lum >= fill_lum / DARK_INK_LUM, "#FFFFFF", "#1A1A17")
source = ColumnDataSource(long)

p = figure(
    width=2400,
    height=2400,
    title="confusion-matrix · python · bokeh · anyplot.ai",
    x_range=list(df.columns),
    y_range=list(reversed(df.index)),  # first class at the top
    x_axis_label=PRED_LABEL,
    y_axis_label=TRUE_LABEL,
    tools="",
    toolbar_location=None,
    min_border_left=190,
    min_border_right=60,
    min_border_top=120,
    min_border_bottom=170,
)

p.rect(
    x=PRED_LABEL,
    y=TRUE_LABEL,
    width=1,
    height=1,
    source=source,
    fill_color=transform(COUNT, mapper),
    line_color=PAGE_BG,
    line_width=4,
)

labels = LabelSet(
    x=PRED_LABEL,
    y=TRUE_LABEL,
    text="text",
    text_color="text_color",
    text_font_size="38pt",
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
    source=source,
)
p.add_layout(labels)

# Style
p.title.text_font_size = "44pt"
p.title.text_font_style = "bold"
p.title.align = "center"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "36pt"
p.yaxis.axis_label_text_font_size = "36pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "30pt"
p.yaxis.major_label_text_font_size = "30pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.xaxis.major_tick_line_width = 2
p.yaxis.major_tick_line_width = 2

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

color_bar = ColorBar(
    color_mapper=mapper,
    title=COUNT,
    title_text_font_size="30pt",
    title_text_color=INK,
    major_label_text_font_size="26pt",
    major_label_text_color=INK_SOFT,
    label_standoff=14,
    bar_line_color=INK_SOFT,
    bar_line_width=2,
    major_tick_line_color=INK_SOFT,
    width=36,
    padding=30,
    background_fill_color=PAGE_BG,
)
p.add_layout(color_bar, "right")

# Save interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 2400, 2400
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
# paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
