""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import math
import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# Remove current directory from sys.path to avoid shadowing bokeh module
_impl_dir = str(Path(__file__).parent.resolve())
for _p in ("", ".", _impl_dir):
    while _p in sys.path:
        sys.path.remove(_p)

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, CustomJS, DataRange1d, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"


# Imprint sequential ramp, marks stops of the current theme — temperature is a
# single-polarity magnitude drawn as a line on the page, so imprint_seq for marks.
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
ANYPLOT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants
DAYS_PER_YEAR = 365.25
# Mean length in days and pandas period code of each cycle period one revolution can stand for
CYCLE_DAYS = {"year": DAYS_PER_YEAR, "month": DAYS_PER_YEAR / 12, "week": 7.0, "day": 1.0}
CYCLE_FREQ = {"year": "Y", "month": "M", "week": "W", "day": "D"}
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
# Days elapsed since Jan 1 for each month's start (0-indexed, non-leap)
MONTH_DAY_OFFSETS = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Temperature (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: daily average temperatures (synthetic) for a temperate city, 2019–2023; replace this block with
# your own table, for example df = pd.read_csv("temperatures.csv", parse_dates=["Date"])
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
n = len(dates)
day_of_year = dates.day_of_year.values.astype(float)
year_offset = (dates.year.values - 2019).astype(float)

# Seasonal sinusoidal pattern with slight warming trend and noise
temperature = (
    12.0 + 14.0 * np.sin(2 * np.pi * (day_of_year - 80) / 365) + 0.3 * year_offset + np.random.normal(0, 2.5, n)
)
df = pd.DataFrame({DATE: dates, TEMPERATURE: temperature, CYCLE: "year"})

# Plot: reads only df and the constants above
obs_dates = pd.to_datetime(df[DATE])
temperature_vals = df[TEMPERATURE].to_numpy(dtype=float)
# An unknown cycle period falls back to a yearly spiral, the one the month grid below subdivides
cycle_period = str(df[CYCLE].iloc[0]).lower()
cycle_freq = CYCLE_FREQ.get(cycle_period, CYCLE_FREQ["year"])
cycle_days = CYCLE_DAYS.get(cycle_period, DAYS_PER_YEAR)
cycle_of_row = obs_dates.dt.to_period(cycle_freq)
cycles = list(cycle_of_row.unique())

# Per-cycle mean temperature — surfaces the multi-cycle warming trend as a number
# alongside each cycle label, rather than leaving it to be inferred from color alone.
cycle_avg_temp = df[TEMPERATURE].groupby(cycle_of_row, sort=False).mean()
warming_delta = float(cycle_avg_temp.iloc[-1] - cycle_avg_temp.iloc[0])

# Archimedean spiral: r grows linearly with θ; one cycle ≈ one full revolution
days_elapsed = (obs_dates - obs_dates.min()).dt.days.to_numpy(dtype=float)
num_rev = float(len(cycles))
theta = 2 * np.pi * days_elapsed / cycle_days  # continuous accumulated angle

inner_r = 150.0
outer_r = 640.0
r = inner_r + (outer_r - inner_r) * theta / (num_rev * 2 * np.pi)

# Cartesian coordinates — start at 12 o'clock (top), advance clockwise
phi0 = np.pi / 2
x = r * np.cos(phi0 - theta)
y = r * np.sin(phi0 - theta)

# Segment endpoints + midpoint temperatures for color mapping
x0, y0, x1, y1 = x[:-1], y[:-1], x[1:], y[1:]
seg_temp = (temperature_vals[:-1] + temperature_vals[1:]) / 2
date_strs = obs_dates.iloc[:-1].dt.strftime("%Y-%m-%d").tolist()
source = ColumnDataSource({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "temp": seg_temp, "date": date_strs})

# Color mapper (Imprint sequential ramp for continuous temperature values)
t_min, t_max = float(np.nanmin(temperature_vals)), float(np.nanmax(temperature_vals))
mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=t_min, high=t_max)

# Figure — match_aspect keeps one data unit the same number of pixels on both
# axes, so the spiral stays circular although the color bar narrows the frame
p = figure(
    width=2400,
    height=2400,
    title="spiral-timeseries · python · bokeh · anyplot.ai",
    toolbar_location=None,
    match_aspect=True,
    x_range=DataRange1d(range_padding=0.08),
    y_range=DataRange1d(range_padding=0.08),
)

# Month radial dividers and rim labels (one per month, at fixed angular positions)
month_ang = phi0 - 2 * np.pi * np.array(MONTH_DAY_OFFSETS) / DAYS_PER_YEAR
r_inner_line, r_outer_line, label_r = inner_r * 0.82, outer_r * 1.07, outer_r * 1.17
p.multi_line(
    xs=[[r_inner_line * np.cos(a), r_outer_line * np.cos(a)] for a in month_ang],
    ys=[[r_inner_line * np.sin(a), r_outer_line * np.sin(a)] for a in month_ang],
    line_color=INK_SOFT,
    line_alpha=0.25,
    line_width=2,
    line_dash="dashed",
)
p.text(
    x=label_r * np.cos(month_ang),
    y=label_r * np.sin(month_ang),
    text=MONTH_NAMES,
    text_align="center",
    text_baseline="middle",
    text_color=INK_MUTED,
    text_font_size="32pt",
)

# Outer boundary ring — annotates the final revolution's edge more prominently
p.circle(x=0, y=0, radius=outer_r * 1.02, fill_color=None, line_color=INK_SOFT, line_alpha=0.35, line_width=2.5)

# Cycle labels — right-anchored just left of the Jan 1 divider (x=0) and sitting
# on top of each revolution's starting radius, in the gap to the next revolution,
# so the arc that closes the previous revolution never runs through the text
rev_gap = (outer_r - inner_r) / num_rev
for yi, cycle in enumerate(cycles):
    yr_r = inner_r + rev_gap * yi
    p.add_layout(
        Label(
            x=-22,
            y=yr_r + 0.14 * rev_gap,
            text=str(cycle),
            text_align="right",
            text_baseline="bottom",
            text_color=INK,
            text_font_size="36pt",
            text_font_style="bold",
        )
    )

# Trend callout — the spiral's empty center hole (r < inner_r) is otherwise
# unused, so it becomes a compact summary of the multi-year warming trend.
# This gives the reader an explicit number for the trend the color ramp only
# implies, without disturbing the month grid or year-label ring.
p.add_layout(
    Label(
        x=0,
        y=16,
        text=f"{warming_delta:+.1f}°C",
        text_align="center",
        text_baseline="bottom",
        text_color=INK,
        text_font_size="34pt",
        text_font_style="bold",
    )
)
p.add_layout(
    Label(
        x=0,
        y=8,
        text=f"{'warming' if warming_delta >= 0 else 'cooling'}, {cycles[0]} → {cycles[-1]}",
        text_align="center",
        text_baseline="top",
        text_color=INK_MUTED,
        text_font_size="18pt",
    )
)

# Spiral segments colored by temperature
seg_renderer = p.segment(
    x0="x0", y0="y0", x1="x1", y1="y1", line_color={"field": "temp", "transform": mapper}, line_width=9, source=source
)

# Hover halo — a CustomJS-driven bokeh-native touch: an initially empty glyph
# source that the HoverTool's JS callback repositions onto the hovered segment,
# ringing it in the page's ink color. More distinctive than a bare tooltip since
# it reinforces exactly which point on the spiral the tooltip refers to.
halo_source = ColumnDataSource({"x": [], "y": []})
p.scatter(
    x="x",
    y="y",
    source=halo_source,
    marker="circle",
    size=22,
    fill_color=None,
    line_color=INK,
    line_width=3,
    line_alpha=0.9,
)

hover = HoverTool(
    renderers=[seg_renderer],
    tooltips=[(DATE, "@date"), ("Temperature", "@temp{0.1f} °C")],
    line_policy="interp",
    callback=CustomJS(
        args={"seg_source": source, "halo_source": halo_source},
        code="""
        const indices = cb_data.index.indices
        if (indices.length > 0) {
            const i = indices[0]
            halo_source.data = {x: [seg_source.data['x1'][i]], y: [seg_source.data['y1'][i]]}
        } else {
            halo_source.data = {x: [], y: []}
        }
        halo_source.change.emit()
        """,
    ),
)
p.add_tools(hover)

# Color bar — larger than the previous regen (40x600 on a 3600px canvas read as
# tiny); at 50x650 against the new 2400px canvas it reads as a clear, legible key.
color_bar = ColorBar(
    color_mapper=mapper,
    title=TEMPERATURE,
    title_text_font_size="30pt",
    title_text_color=INK_SOFT,
    major_label_text_font_size="26pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    bar_line_color=INK_SOFT,
    width=50,
    height=650,
    label_standoff=14,
)
p.add_layout(color_bar, "right")

# Theme chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.align = "center"
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
# Pin the viewport exactly via CDP — headless Chrome's --window-size sets the
# OUTER window and still reserves a phantom title-bar height, so innerHeight
# (and thus the screenshot) would otherwise come out short of H.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color, so no white shows through the canvas's anti-aliased edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
