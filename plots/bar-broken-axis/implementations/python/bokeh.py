""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import math
import os
import textwrap
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, LabelSet, Range1d, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — every bar has this one color


# Constants
def nice_step(x):
    """The 1-2-5 step at or above x."""
    base = 10 ** math.floor(math.log10(x))
    return next(m * base for m in (1, 2, 5, 10) if m * base >= x)


# Columns: set these to your table's column names
APPLIANCE = "Appliance"  # role: category
ENERGY = "Electricity use in January (kWh)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("appliances.csv")
df = pd.DataFrame(
    {
        APPLIANCE: [
            "Refrigerator",
            "Washing machine",
            "Dishwasher",
            "Television",
            "Laptop",
            "Wi-Fi router",
            "LED lighting",
            "Garden pond pump",
            "Air-source heat pump",
        ],
        ENERGY: [38, 16, 22, 11, 4, 7, 19, 0, 620],
    }
)

# Plot: reads only df and the constants above
values = df[ENERGY].astype(float).to_numpy()
present = np.sort(values[~np.isnan(values)])
n = len(df)

# The skipped range comes from the widest gap between the sorted values
gaps = np.diff(present) if len(present) > 1 else np.array([0.0])
widest = int(np.argmax(gaps))
below, above = (present[widest], present[widest + 1]) if gaps.size and gaps[widest] > 0 else (0.0, 0.0)
step = nice_step(max(below, np.nanmax(values) / 50, 1e-9) / 4)
lower_end = math.ceil((below + 1.5 * step) / step) * step
upper_start = math.floor((above - 1.5 * step) / step) * step
upper_end = math.ceil((np.nanmax(values) + step) / step) * step
has_break = upper_start - lower_end >= 2 * step
if has_break:
    lower_end = max(lower_end, math.ceil((upper_end - upper_start) / step) * step)  # lower part ≥ half
    has_break = upper_start - lower_end >= 2 * step
if not has_break:
    lower_end = upper_start = upper_end
gap = 0.07 * (lower_end + upper_end - upper_start) if has_break else 0.0


def to_plot(v):
    """Data value → plot coordinate: identity below the gap, shifted down above it."""
    return np.where(v > lower_end, v - upper_start + lower_end + gap, v)


labels = [f"{v:,.0f}" if v == round(v) else f"{v:,.1f}" for v in np.nan_to_num(values)]
bars = pd.DataFrame(
    {
        "x": np.arange(n),
        "name": df[APPLIANCE].astype(object).fillna("").map(str),
        "value": values,
        "label": np.where(np.isnan(values), "", labels),
        "lower_top": np.minimum(values, lower_end),
        "top": to_plot(values),
    }
)
cut = bars[bars["value"] > lower_end]
bar_width = 0.62
axis_x = -0.58
W, H, BORDER_LEFT, BORDER_RIGHT = 3200, 1800, 260, 60
TICK_PX = 18
# The frame starts one tick length left of the axis line: the axis's own ticks point inward up to the line,
# and the axis slashes, centred on the line, stay inside the frame instead of being clipped
tick_len = TICK_PX * (n - 0.5 - axis_x) / (W - BORDER_LEFT - BORDER_RIGHT - TICK_PX)
y_top = to_plot(np.array([upper_end]))[0]

title = "Home Electricity in January · bar-broken-axis · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    x_range=Range1d(axis_x - tick_len, n - 0.5),
    y_range=Range1d(0, y_top),
    x_axis_label=APPLIANCE,
    y_axis_label=ENERGY,
    toolbar_location=None,
    min_border_bottom=230,
    min_border_left=BORDER_LEFT,
    min_border_top=60,
    min_border_right=BORDER_RIGHT,
)
p.title.text = title
p.title.text_font_size = f"{round(50 * min(1.0, 67 / len(title)))}pt"
p.title.text_color = INK
if has_break:
    p.add_layout(
        Title(
            text=f"Value axis skips {lower_end:,.0f} to {upper_start:,.0f} — slashes mark the cut bars",
            text_font_size="34pt",
            text_color=INK_SOFT,
            text_font_style="italic",
        ),
        "above",
    )

# Bars: one piece from zero, a second piece above the gap for every bar that crosses it
source = ColumnDataSource(bars)
lower = p.vbar(x="x", bottom=0, top="lower_top", width=bar_width, source=source, color=BRAND, line_color=None)
upper = p.vbar(
    x="x",
    bottom=lower_end + gap,
    top="top",
    width=bar_width,
    source=ColumnDataSource(cut),
    color=BRAND,
    line_color=None,
)

# Value labels on top of every bar, a 0 on the baseline for a zero bar
p.add_layout(
    LabelSet(
        x="x",
        y="top",
        text="label",
        source=source,
        text_align="center",
        y_offset=14,
        text_font_size="36pt",
        text_font_style="bold",
        text_color=INK,
    )
)

# Value axis drawn by hand so its line can stop at the gap
ticks = list(np.arange(0, lower_end + step / 2, step))
if has_break:
    ticks += list(np.arange(upper_start, upper_end + step / 2, step))
tick_y = [float(to_plot(np.array([t]))[0]) for t in ticks]
pieces_y0, pieces_y1 = ([0, lower_end + gap], [lower_end, y_top]) if has_break else ([0], [y_top])
p.segment(x0=axis_x, y0=pieces_y0, x1=axis_x, y1=pieces_y1, line_color=INK_SOFT, line_width=3)

# Break marks: the same pair of parallel slashes on the axis and across every cut bar
if has_break:
    rise = gap * 0.25
    half = bar_width * 0.55
    axis_rise = rise * tick_len / half  # same slope as the slashes across the bars
    ends = [lower_end, lower_end + gap]
    p.segment(
        x0=axis_x - tick_len,
        y0=[y - axis_rise for y in ends],
        x1=axis_x + tick_len,
        y1=[y + axis_rise for y in ends],
        line_color=INK,
        line_width=5,
    )
    for y in ends:
        p.segment(x0=cut["x"] - half, y0=y - rise, x1=cut["x"] + half, y1=y + rise, line_color=INK, line_width=5)

p.add_tools(HoverTool(renderers=[lower, upper], tooltips=[(APPLIANCE, "@name"), (ENERGY, "@label")]))

# Axes and chrome
p.yaxis.ticker = FixedTicker(ticks=tick_y)
p.yaxis.major_label_overrides = {y: f"{t:,.0f}" for y, t in zip(tick_y, ticks, strict=True)}
p.yaxis.axis_line_color = None
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_width = 3
p.yaxis.major_tick_in = TICK_PX
p.yaxis.major_tick_out = 0
p.yaxis.minor_tick_line_color = None
p.yaxis.major_label_standoff = 4
p.xaxis.ticker = FixedTicker(ticks=list(range(n)))
p.xaxis.major_label_overrides = {i: "\n".join(textwrap.wrap(name, 12)) for i, name in enumerate(bars["name"])}
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 3
p.xaxis.major_label_standoff = 14
for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_width = 2
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html", title=title)
save(p)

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
