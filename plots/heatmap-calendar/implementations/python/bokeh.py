"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, FixedTicker, HoverTool, LinearColorMapper, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled cells (fields stops), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
YEAR = "Year"  # derived column: calendar year
WEEK = "Week"  # derived column: week column within its year, each week from Monday to Sunday
WEEKDAY = "Weekday"  # derived column: weekday number, Monday = 0
ROW = "Row"  # derived column: vertical position of the tile, the year's block included
TIP_DATE = "TipDate"  # derived column: hover line with the date
TIP_VALUE = "TipValue"  # derived column: hover line with the value
TILE = 0.9  # tile edge in grid units
BLOCK_PITCH = 11.0  # vertical grid units from one year's calendar to the next
TICK_STEP = 20  # color bar label step

# Columns: set these to your table's column names
DATE = "Date"  # role: date
VALUE = "Emergency visits per day"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("visits.csv", parse_dates=["Date"])
rng = np.random.default_rng(42)
dates = pd.date_range(start="2023-01-01", end="2024-12-31", freq="D")
season = 32 * np.cos(2 * np.pi * (dates.dayofyear - 20) / 365.25)  # a wave each winter
august = -16 * np.exp(-0.5 * ((dates.dayofyear - 225) / 14) ** 2)  # a quieter August
weekday_effect = np.array([28, 8, 0, 0, 3, -8, -7])[dates.day_of_week]  # Mondays busiest
visits = 118 + season + august + weekday_effect + rng.normal(0, 9, len(dates))
df = pd.DataFrame({DATE: dates, VALUE: np.clip(np.round(visits), 60, 190).astype(int)})


# Plot
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# One calendar per year: a column is one week from Monday to Sunday, also when the year starts mid-week
df[YEAR] = df[DATE].dt.year
year_start = pd.to_datetime(df[YEAR].astype(str) + "-01-01")
df[WEEKDAY] = df[DATE].dt.day_of_week
df[WEEK] = ((df[DATE] - year_start).dt.days + year_start.dt.day_of_week) // 7
years = sorted(df[YEAR].unique())
df[ROW] = -df[WEEKDAY] - df[YEAR].map({y: i * BLOCK_PITCH for i, y in enumerate(years)})
df[TIP_DATE] = df[DATE].dt.strftime("%a, %b %-d, %Y")
df[TIP_VALUE] = df[VALUE].astype(str) + " visits"

seq256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
mapper = LinearColorMapper(palette=seq256, low=df[VALUE].min(), high=df[VALUE].max())

# Month names centered over their days, and the year above each calendar
months = (
    df.assign(Month=df[DATE].dt.month, Name=df[DATE].dt.strftime("%b"))
    .groupby([YEAR, "Month"])
    .agg(first=(WEEK, "min"), last=(WEEK, "max"), name=("Name", "first"))
    .reset_index()
)
months["x"] = (months["first"] + months["last"]) / 2
months["y"] = months[YEAR].map({y: 1.3 - i * BLOCK_PITCH for i, y in enumerate(years)})
year_labels = pd.DataFrame({"x": -0.5, "y": [2.5 - i * BLOCK_PITCH for i in range(len(years))], "name": years})
year_labels["name"] = year_labels["name"].astype(str)

# Weekday names beside each calendar
weekday_ticks = {-d - i * BLOCK_PITCH: WEEKDAYS[d] for i in range(len(years)) for d in range(7)}

title = "heatmap-calendar · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(-0.6, df[WEEK].max() + 0.6),
    y_range=Range1d(-(len(years) - 1) * BLOCK_PITCH - 6.6, 3.6),
    match_aspect=True,
    tools="",
    toolbar_location=None,
    min_border_bottom=90,
    min_border_left=190,
    min_border_top=40,
    min_border_right=40,
)

tiles = p.rect(
    x=WEEK,
    y=ROW,
    width=TILE,
    height=TILE,
    source=ColumnDataSource(df),
    fill_color={"field": VALUE, "transform": mapper},
    line_color=None,
    # Inspection glyph (bokeh-specific): tiles dim under the HoverTool cursor
    hover_fill_alpha=0.75,
)

# One hover box per tile: the date, then the value, at the size of the weekday names
p.add_tools(
    HoverTool(
        renderers=[tiles], tooltips=f"<div style='font-size:34pt; line-height:1.3'>@{TIP_DATE}<br>@{TIP_VALUE}</div>"
    )
)

# Month names over their days and the year above each calendar
p.text(
    x="x",
    y="y",
    text="name",
    source=ColumnDataSource(months),
    text_align="center",
    text_baseline="middle",
    text_font_size="34pt",
    text_color=INK_SOFT,
)
p.text(
    x="x",
    y="y",
    text="name",
    source=ColumnDataSource(year_labels),
    text_align="left",
    text_baseline="middle",
    text_font_size="42pt",
    text_font_style="bold",
    text_color=INK,
)

p.xaxis.visible = False
p.yaxis.ticker = FixedTicker(ticks=list(weekday_ticks))
p.yaxis.major_label_overrides = weekday_ticks

color_bar = ColorBar(
    color_mapper=mapper,
    ticker=FixedTicker(
        ticks=list(range(-(-int(df[VALUE].min()) // TICK_STEP) * TICK_STEP, int(df[VALUE].max()) + 1, TICK_STEP))
    ),
    orientation="horizontal",
    label_standoff=12,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    title=VALUE,
    title_text_font_size="34pt",
    title_text_color=INK,
    background_fill_color=ELEVATED_BG,
    width=1400,
    height=60,
    padding=20,
)
p.add_layout(color_bar, "below")

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK

p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = None
p.yaxis.major_tick_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save: HTML, then a Selenium screenshot of it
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
# Pin the viewport exactly: headless Chrome's outer window includes non-viewport chrome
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
