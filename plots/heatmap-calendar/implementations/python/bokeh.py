"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-23
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    FixedTicker,
    LinearAxis,
    LinearColorMapper,
    Range1d,
    Span,
    Title,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (continuous fields ramp below is built from its stops)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot, as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
DATE = "Date"  # role: date
CONTRIBUTIONS = "Contributions (count)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv", parse_dates=["Date"])
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")

# Simulate GitHub-style contributions with realistic patterns
values = []
for date in dates:
    base = 2 if date.weekday() >= 5 else 5
    val = np.random.poisson(base)
    if np.random.random() < 0.05:
        val += np.random.randint(5, 15)
    if np.random.random() < 0.15:
        val = 0
    values.append(val)

df = pd.DataFrame({DATE: dates, CONTRIBUTIONS: values})

# Plot: reads only df and the constants above
WEEKDAY, WEEK = "weekday", "week"
first_monday = df[DATE].min().normalize() - pd.Timedelta(days=df[DATE].min().weekday())
cells = pd.DataFrame(
    {
        WEEKDAY: [WEEKDAY_NAMES[w] for w in df[DATE].dt.day_of_week],
        WEEK: (df[DATE] - first_monday).dt.days // 7,
        CONTRIBUTIONS: df[CONTRIBUTIONS],
        DATE: df[DATE].dt.strftime("%Y-%m-%d"),
    }
)
source = ColumnDataSource(cells)

ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=0, high=df[CONTRIBUTIONS].max())

# Month positions for the top axis and separator lines
month_starts = cells.groupby(df[DATE].dt.to_period("M"))[WEEK].min()
month_ticks = month_starts.tolist()
month_labels = {int(week): MONTH_NAMES[period.month - 1] for period, week in month_starts.items()}

# Peak contribution day, highlighted as the visual focal point
peak = df[CONTRIBUTIONS].idxmax()
peak_week = int(cells.loc[peak, WEEK])
peak_weekday = cells.loc[peak, WEEKDAY]

# Longest streak of consecutive days with contributions, for the data-driven subtitle
streak = longest_streak = 0
for v in df[CONTRIBUTIONS]:
    streak = streak + 1 if pd.notna(v) and v > 0 else 0
    longest_streak = max(longest_streak, streak)

title = "heatmap-calendar · python · bokeh · anyplot.ai"
subtitle = (
    f"Peak day: {df.loc[peak, DATE].strftime('%b %-d')} ({int(df.loc[peak, CONTRIBUTIONS])} contributions) "
    f"· Longest streak: {longest_streak} days"
)

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(-0.7, cells[WEEK].max() + 0.7),
    y_range=list(reversed(WEEKDAY_NAMES)),
    y_axis_label="Day of Week",
    tools="hover",
    tooltips=[(DATE, f"@{{{DATE}}}"), (CONTRIBUTIONS, f"@{{{CONTRIBUTIONS}}}")],
    toolbar_location=None,
    min_border_bottom=50,
    min_border_left=200,
    min_border_top=250,
    min_border_right=260,
)

p.rect(
    x=WEEK,
    y=WEEKDAY,
    width=0.9,
    height=0.9,
    source=source,
    fill_color={"field": CONTRIBUTIONS, "transform": mapper},
    line_color=PAGE_BG,
    line_width=2,
    # Inspection glyph (bokeh-specific): cells pop under the HoverTool cursor
    # without any CustomJS wiring, distinct from a plain static rect.
    hover_fill_alpha=0.75,
    hover_line_color=INK,
    hover_line_width=3,
)

# Peak day focal point: outline only, in a PAGE_BG halo so it reads on the darkest cell too
p.rect(x=[peak_week], y=[peak_weekday], width=1.0, height=1.0, fill_color=None, line_color=PAGE_BG, line_width=9)
p.rect(x=[peak_week], y=[peak_weekday], width=0.9, height=0.9, fill_color=None, line_color=INK, line_width=5)

# Month divider lines: structural guide, not a text annotation
for week in month_ticks[1:]:
    p.add_layout(Span(location=week - 0.5, dimension="height", line_color=INK_SOFT, line_alpha=0.25, line_width=1))

# Month labels along the top, per spec ("top or as section headers")
p.xaxis.visible = False
month_axis = LinearAxis(ticker=FixedTicker(ticks=month_ticks), major_label_overrides=month_labels, axis_label="Month")
p.add_layout(month_axis, "above")

# Data-driven subtitle between the title and the month axis. Bokeh stacks "above"
# layout renderers with each new addition inserted closer to the frame, so adding
# this after month_axis puts it above the axis.
p.add_layout(Title(text=subtitle, text_font_size="26pt", text_color=INK_SOFT, text_font_style="italic"), "above")

# Color bar
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=6),
    label_standoff=12,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    title=CONTRIBUTIONS,
    title_text_font_size="34pt",
    title_text_color=INK,
    background_fill_color=ELEVATED_BG,
    width=60,
    location=(0, 0),
)
p.add_layout(color_bar, "right")

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK

p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

month_axis.axis_label_text_font_size = "42pt"
month_axis.axis_label_text_color = INK
month_axis.major_label_text_font_size = "34pt"
month_axis.major_label_text_color = INK_SOFT
month_axis.axis_line_color = INK_SOFT
month_axis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Save: export_png needs a working chromedriver, so screenshot the saved HTML with Selenium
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
# Headless Chrome's outer window size includes non-viewport chrome, so pin the viewport via CDP
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so no white edge shows through the canvas
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
