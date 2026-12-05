"""anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: bokeh 3.9.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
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
from bokeh.models import ColorBar, ColumnDataSource, CustomJS, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (categorical order) and the sequential ramp for marks
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Constants
PERIOD_DAYS = {"year": 365.25}  # days in one revolution, by cycle period

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMP = "Temperature (°C)"  # role: value
CYCLE = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
# Daily average temperatures (synthetic) for a temperate city, 2019–2023
np.random.seed(42)
dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
day_of_year = dates.day_of_year.values.astype(float)
year_offset = (dates.year.values - 2019).astype(float)
# Seasonal sinusoid with a slight warming trend and noise
temperature = (
    12.0
    + 14.0 * np.sin(2 * np.pi * (day_of_year - 80) / 365)
    + 0.3 * year_offset
    + np.random.normal(0, 2.5, len(dates))
)
df = pd.DataFrame({DATE: dates, TEMP: temperature, CYCLE: "year"})

# Plot: reads only df and the constants above
cycle_days = PERIOD_DAYS.get(str(df[CYCLE].iloc[0]), 365.25)
start = df[DATE].min()
start_cycle = pd.Timestamp(year=start.year, month=1, day=1)

# Warming trend: mean of the last cycle minus mean of the first
by_year = df.groupby(df[DATE].dt.year, sort=False)[TEMP].mean()
warming_delta = by_year.iloc[-1] - by_year.iloc[0]

# Archimedean spiral: r grows linearly with the accumulated angle, one revolution per cycle
days_elapsed = (df[DATE] - start).dt.days.to_numpy(dtype=float)
theta = 2 * np.pi * days_elapsed / cycle_days
num_rev = theta.max() / (2 * np.pi)
inner_r = 150.0
outer_r = 640.0
gap = (outer_r - inner_r) / num_rev  # radial spacing between revolutions
r = inner_r + (outer_r - inner_r) * theta / theta.max()

# Cartesian coordinates: start at 12 o'clock, advance clockwise
phi0 = np.pi / 2
x = r * np.cos(phi0 - theta)
y = r * np.sin(phi0 - theta)

# One segment per pair of consecutive observations, colored by its mean temperature
segments = pd.DataFrame(
    {
        "x0": x[:-1],
        "y0": y[:-1],
        "x1": x[1:],
        "y1": y[1:],
        DATE: df[DATE].iloc[:-1].dt.strftime("%Y-%m-%d").to_numpy(),
        TEMP: ((df[TEMP].iloc[:-1].to_numpy() + df[TEMP].iloc[1:].to_numpy()) / 2),
    }
)
source = ColumnDataSource(segments)
mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=float(df[TEMP].min()), high=float(df[TEMP].max()))

# Equal data scales on both axes: a square frame over a symmetric range
view = outer_r * 1.27
FRAME = 2060
p = figure(
    width=2400,
    height=2400,
    frame_width=FRAME,
    frame_height=FRAME,
    title="spiral-timeseries · python · bokeh · anyplot.ai",
    toolbar_location=None,
    x_range=(-view, view),
    y_range=(-view, view),
    min_border_left=40,
    min_border_right=40,
    min_border_top=50,
    min_border_bottom=30,
)

# Radial dividers and rim labels: one per month, at the month's angular position
months = pd.date_range(start_cycle, periods=12, freq="MS")
for month in months:
    ang = phi0 - 2 * np.pi * (month - start_cycle).days / cycle_days
    r_inner_line = inner_r * 0.82
    r_outer_line = outer_r * 1.07
    p.line(
        [r_inner_line * np.cos(ang), r_outer_line * np.cos(ang)],
        [r_inner_line * np.sin(ang), r_outer_line * np.sin(ang)],
        line_color=INK_SOFT,
        line_alpha=0.25,
        line_width=2,
        line_dash="dashed",
    )
    label_r = outer_r * 1.17
    p.add_layout(
        Label(
            x=label_r * np.cos(ang),
            y=label_r * np.sin(ang),
            text=month.strftime("%b"),
            text_align="center",
            text_baseline="middle",
            text_color=INK_MUTED,
            text_font_size="32pt",
        )
    )

# Outer boundary ring
p.circle(x=0, y=0, radius=outer_r * 1.02, fill_color=None, line_color=INK_SOFT, line_alpha=0.35, line_width=2.5)

# Cycle labels: right-anchored left of the first spoke, centered in the gap between the
# arc that starts the cycle and the one before it, so no arc runs behind the text
for k in range(math.ceil(num_rev - 1e-6)):
    cycle_start_r = inner_r + gap * k
    p.add_layout(
        Label(
            x=-22,
            y=cycle_start_r - gap / 2,
            text=str((start_cycle + pd.DateOffset(years=k)).year),
            text_align="right",
            text_baseline="middle",
            text_color=INK,
            text_font_size="36pt",
            text_font_style="bold",
        )
    )

# Warming trend in the spiral's empty center
p.add_layout(
    Label(
        x=0,
        y=14,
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
        x=0, y=6, text="warming", text_align="center", text_baseline="top", text_color=INK_MUTED, text_font_size="34pt"
    )
)

# Spiral segments colored by temperature
seg_renderer = p.segment(
    x0="x0", y0="y0", x1="x1", y1="y1", line_color={"field": TEMP, "transform": mapper}, line_width=9, source=source
)

# Hover halo: a CustomJS callback moves this initially empty glyph onto the hovered segment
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
    tooltips=[(DATE, f"@{{{DATE}}}"), (TEMP, f"@{{{TEMP}}}{{0.1f}}")],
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

# Color bar
color_bar = ColorBar(
    color_mapper=mapper,
    title=TEMP,
    title_text_font_size="34pt",
    title_text_color=INK_SOFT,
    major_label_text_font_size="34pt",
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
# Pin the viewport exactly: headless --window-size sets the outer window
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
