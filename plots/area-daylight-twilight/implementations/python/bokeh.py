""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import math
import os
import time
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, FixedTicker, Legend, LegendItem, MonthsTicker, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the categorical hues, unused here because the bands are ordered steps of imprint_seq
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq, fields stops: the bands fill the whole plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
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


# Constants
BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]  # dark to light
DAY_HOURS = 24
PLACE = "Edinburgh, Europe/London"  # the place and the time zone the table was computed for

# Columns: set these to your table's column names
DATE = "Date"  # role: date
ASTRO_DAWN = "Astronomical dawn (h)"  # role: astronomical_dawn
NAUTICAL_DAWN = "Nautical dawn (h)"  # role: nautical_dawn
CIVIL_DAWN = "Civil dawn (h)"  # role: civil_dawn
SUNRISE = "Sunrise (h)"  # role: sunrise
SUNSET = "Sunset (h)"  # role: sunset
CIVIL_DUSK = "Civil dusk (h)"  # role: civil_dusk
NAUTICAL_DUSK = "Nautical dusk (h)"  # role: nautical_dusk
ASTRO_DUSK = "Astronomical dusk (h)"  # role: astronomical_dusk

# Data: replace this block with your own table, for example df = pd.read_csv("sun_times.csv")
# Sun times for a back garden in Edinburgh (55.95 N, 3.19 W) in 2025, from the NOAA solar position
# equations, as local clock hours (Europe/London, with summer time); empty when the sun never gets there
latitude, longitude, zone = 55.953, -3.188, ZoneInfo("Europe/London")
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
day_of_year = days.day_of_year.to_numpy()
utc_offset = np.array([zone.utcoffset(datetime(d.year, d.month, d.day, 12)).total_seconds() / 3600 for d in days])
phi = np.radians(latitude)


def sun_event(altitude, side):
    """Local clock hour when the sun's center passes the altitude (degrees), side -1 morning, +1 evening."""
    hour_utc = np.full(len(days), 12.0 - longitude / 15)
    for _ in range(3):  # refine with the sun's position at the event itself
        g = 2 * np.pi / 365 * (day_of_year - 1 + (hour_utc - 12) / 24)
        eq_time = 229.18 * (
            0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g)
        )
        decl = (
            0.006918
            - 0.399912 * np.cos(g)
            + 0.070257 * np.sin(g)
            - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g)
            - 0.002697 * np.cos(3 * g)
            + 0.00148 * np.sin(3 * g)
        )
        cos_ha = (np.sin(np.radians(altitude)) - np.sin(phi) * np.sin(decl)) / (np.cos(phi) * np.cos(decl))
        hour_angle = np.degrees(np.arccos(np.where(np.abs(cos_ha) <= 1, cos_ha, np.nan)))
        hour_utc = 12 - longitude / 15 - eq_time / 60 + side * hour_angle / 15
    return np.round((hour_utc + utc_offset) % 24, 3)


df = pd.DataFrame(
    {
        DATE: days,
        ASTRO_DAWN: sun_event(-18, -1),
        NAUTICAL_DAWN: sun_event(-12, -1),
        CIVIL_DAWN: sun_event(-6, -1),
        SUNRISE: sun_event(-0.833, -1),
        SUNSET: sun_event(-0.833, 1),
        CIVIL_DUSK: sun_event(-6, 1),
        NAUTICAL_DUSK: sun_event(-12, 1),
        ASTRO_DUSK: sun_event(-18, 1),
    }
)

# Plot: reads only df and the constants above
table = df.sort_values(DATE).reset_index(drop=True)
day = pd.Timedelta(days=1)
edges = pd.concat([table[DATE], table[DATE].tail(1) + day], ignore_index=True)  # step edges, one per day plus the end

# Each band from astronomical twilight to daylight is the span from its dawn to its dusk, painted
# from dark to light over a full night layer, so the bands nest and the whole day stays filled
levels = [(ASTRO_DAWN, ASTRO_DUSK), (NAUTICAL_DAWN, NAUTICAL_DUSK), (CIVIL_DAWN, CIVIL_DUSK), (SUNRISE, SUNSET)]
colors = [ramp_color(SEQ_FIELDS, k / (len(BANDS) - 1)) for k in range(len(BANDS))]
colors = colors[::-1] if THEME == "light" else colors  # night at the dark end, daylight at the light end

p = figure(
    width=3200,
    height=1800,
    x_axis_type="datetime",
    x_range=Range1d(edges.iloc[0], edges.iloc[-1]),
    y_range=Range1d(0, DAY_HOURS),
    x_axis_label=f"{DATE} ({table[DATE].dt.year.min()})",
    y_axis_label="Local clock time",
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=200,
    min_border_top=120,
    min_border_right=60,
)

renderers = [
    p.varea_step(
        x=edges, y1=np.zeros(len(edges)), y2=np.full(len(edges), DAY_HOURS), step_mode="after", fill_color=colors[0]
    )
]
for k, (dawn_col, dusk_col) in enumerate(levels, start=1):
    dawn = table[dawn_col].to_numpy(dtype=float)
    dusk = table[dusk_col].to_numpy(dtype=float)
    dawn = np.where(dawn > DAY_HOURS / 2, dawn - DAY_HOURS, dawn)  # a dawn before midnight belongs to the next date
    dusk = np.where(dusk < DAY_HOURS / 2, dusk + DAY_HOURS, dusk)  # a dusk after midnight belongs to the date before
    # An empty time while a lighter band still occurs means the sun never sinks that far: the band runs all night
    lighter = table[[c for pair in levels[k:] for c in pair]].notna().any(axis=1).to_numpy()
    lighter = lighter | (k == len(levels))
    full = (np.isnan(dawn) | np.isnan(dusk)) & lighter
    low = np.where(full, 0, np.clip(dawn, 0, DAY_HOURS))
    high = np.where(full, DAY_HOURS, np.clip(dusk, 0, DAY_HOURS))
    spans = [(low, high)]
    # The part after midnight continues from 00:00 of the next date, the part before it up to 24:00 of the date before
    after = np.r_[np.nan, np.where(dusk > DAY_HOURS, dusk - DAY_HOURS, np.nan)[:-1]]
    spans.append((np.where(np.isnan(after), np.nan, 0), after))
    before = np.r_[np.where(dawn < 0, dawn + DAY_HOURS, np.nan)[1:], np.nan]
    spans.append((before, np.where(np.isnan(before), np.nan, DAY_HOURS)))
    glyphs = [
        p.varea_step(
            x="x",
            y1="y1",
            y2="y2",
            source=ColumnDataSource({"x": edges, "y1": np.r_[y1, y1[-1]], "y2": np.r_[y2, y2[-1]]}),
            step_mode="after",
            fill_color=colors[k],
        )
        for y1, y2 in spans
    ]
    renderers.append(glyphs[0])

legend = Legend(
    items=[LegendItem(label=name, renderers=[renderers[k]]) for k, name in reversed(list(enumerate(BANDS)))],
    location="top_left",
)
p.add_layout(legend, "right")

# Style — title shrunk by the length formula of prompts/plot-generator.md
title = f"{PLACE} · area-daylight-twilight · python · bokeh · anyplot.ai"
p.title.text = title
p.title.text_font_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.xaxis.ticker = MonthsTicker(months=list(range(12)))
p.xaxis.formatter = DatetimeTickFormatter(months="%b", days="%b")
p.yaxis.ticker = FixedTicker(ticks=list(range(0, DAY_HOURS + 1, 2)), minor_ticks=list(range(DAY_HOURS + 1)))
p.yaxis.major_label_overrides = {h: f"{h:02d}:00" for h in range(0, DAY_HOURS + 1, 2)}

for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = INK_SOFT
    axis.minor_tick_line_color = INK_SOFT
    axis.major_tick_out = 12
    axis.minor_tick_out = 6
    axis.major_tick_in = 0
    axis.minor_tick_in = 0

# Hour grid drawn over the bands, so clock times read across the whole year
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.18
p.ygrid.level = "overlay"

p.legend.title = "Sky"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 56
p.legend.glyph_width = 56
p.legend.label_standoff = 18
p.legend.spacing = 16
p.legend.padding = 28
p.legend.margin = 30
p.legend.background_fill_color = PAGE_BG
p.legend.border_line_color = None
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save: interactive HTML, then a screenshot of it with headless Chrome
output_file(f"plot-{THEME}.html", title=title)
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
