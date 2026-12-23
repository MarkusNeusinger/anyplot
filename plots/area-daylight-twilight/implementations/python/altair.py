""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the bands fill the whole plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
# Night takes the ramp's dark end: its high end on the light page, its low end on the dark page
NIGHT_END = 1.0 if THEME == "light" else 0.0

# Constants
BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]  # dark → light
NOON = 12.0  # a dusk before noon on the clock fell after midnight, on the next date
DAY_HOURS = 24.0


def ramp_color(stops, p):
    """Colour at position p of an Imprint ramp, blended in sRGB."""
    pos = [s for s, _ in stops]
    rgb = [[int(h[i : i + 2], 16) for i in (1, 3, 5)] for _, h in stops]
    return "#" + "".join(f"{round(np.interp(p, pos, [c[j] for c in rgb])):02X}" for j in range(3))


# Columns: set these to your table's column names
DATE = "Date"  # role: date
ASTRONOMICAL_DAWN = "Astronomical dawn (local hour)"  # role: astronomical_dawn
NAUTICAL_DAWN = "Nautical dawn (local hour)"  # role: nautical_dawn
CIVIL_DAWN = "Civil dawn (local hour)"  # role: civil_dawn
SUNRISE = "Sunrise (local hour)"  # role: sunrise
SUNSET = "Sunset (local hour)"  # role: sunset
CIVIL_DUSK = "Civil dusk (local hour)"  # role: civil_dusk
NAUTICAL_DUSK = "Nautical dusk (local hour)"  # role: nautical_dusk
ASTRONOMICAL_DUSK = "Astronomical dusk (local hour)"  # role: astronomical_dusk
PLACE = "Place"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sun_times.csv")
# Sun events for the harbour of Bergen, Norway, from the sunrise equation; times as local clock hours
latitude, longitude, zone = 60.39, 5.32, "Europe/Oslo"
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
n = days.to_julian_date().to_numpy() + 0.5 - 2451545.0  # days since J2000.0 at noon
j_star = n - longitude / 360.0
anomaly = np.radians((357.5291 + 0.98560028 * j_star) % 360.0)
center = 1.9148 * np.sin(anomaly) + 0.02 * np.sin(2 * anomaly) + 0.0003 * np.sin(3 * anomaly)
ecliptic = np.radians((np.degrees(anomaly) + center + 180.0 + 102.9372) % 360.0)
transit = 2451545.0 + j_star + 0.0053 * np.sin(anomaly) - 0.0069 * np.sin(2 * ecliptic)
declination = np.arcsin(np.sin(ecliptic) * np.sin(np.radians(23.4397)))
phi = np.radians(latitude)
events = {DATE: days, PLACE: f"Bergen, Norway ({latitude:.2f}° N, {longitude:.2f}° E, {zone})"}
for altitude, dawn, dusk in [
    (-18.0, ASTRONOMICAL_DAWN, ASTRONOMICAL_DUSK),
    (-12.0, NAUTICAL_DAWN, NAUTICAL_DUSK),
    (-6.0, CIVIL_DAWN, CIVIL_DUSK),
    (-0.833, SUNRISE, SUNSET),
]:
    cos_omega = (np.sin(np.radians(altitude)) - np.sin(phi) * np.sin(declination)) / (np.cos(phi) * np.cos(declination))
    omega = np.degrees(np.arccos(np.where(np.abs(cos_omega) <= 1, cos_omega, np.nan)))
    for column, julian in [(dawn, transit - omega / 360.0), (dusk, transit + omega / 360.0)]:
        local = pd.to_datetime((julian - 2440587.5) * 86400.0, unit="s", utc=True).tz_convert(zone)
        events[column] = (local.hour + local.minute / 60.0 + local.second / 3600.0).to_numpy()
df = pd.DataFrame(events)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
DAWNS = [ASTRONOMICAL_DAWN, NAUTICAL_DAWN, CIVIL_DAWN, SUNRISE]  # each lifts the sky one band
DUSKS = [SUNSET, CIVIL_DUSK, NAUTICAL_DUSK, ASTRONOMICAL_DUSK]  # each lowers it one band
top_band = len(BANDS) - 1

table = df.copy()
table[DATE] = pd.to_datetime(table[DATE])
table = table.sort_values(DATE).reset_index(drop=True)
segments = []
carried = []  # dusks after midnight, drawn at the lower edge of the next date
level = None  # the band the sky is in, carried from one date to the next
for _, day in table.iterrows():
    crossings = carried + [(day[c], i + 1, 1) for i, c in enumerate(DAWNS) if pd.notna(day[c])]
    carried = []
    for i, c in enumerate(DUSKS):
        if pd.notna(day[c]):
            (carried if day[c] < NOON else crossings).append((day[c], top_band - 1 - i, -1))
    crossings.sort()
    if level is None and crossings:
        level = crossings[0][1] - crossings[0][2]  # the band the first crossing leaves
    if level is None:
        continue
    # On the date an event stops occurring its partner is missing: the shallower band wins
    edges = [0.0] + [min(max(t, 0.0), DAY_HOURS) for t, _, _ in crossings] + [DAY_HOURS]
    levels = []
    for _, lvl, step in crossings:
        levels.append(min(max(level, lvl - step, 0), top_band))
        level = lvl
    levels.append(min(max(level, 0), top_band))
    for start, end, lvl in zip(edges[:-1], edges[1:], levels, strict=True):
        if end > start:
            segments.append(
                {
                    "day": day[DATE],
                    "next_day": day[DATE] + pd.Timedelta(days=1),
                    "start": start,
                    "end": end,
                    "band": BANDS[lvl],
                    "from": f"{round(start * 60) // 60:02d}:{round(start * 60) % 60:02d}",
                    "to": f"{round(end * 60) // 60:02d}:{round(end * 60) % 60:02d}",
                }
            )
bands = pd.DataFrame(segments)

band_colors = [ramp_color(SEQ_FIELDS, abs(NIGHT_END - i / top_band)) for i in range(len(BANDS))]
band_scale = alt.Scale(domain=BANDS, range=band_colors)
place = table[PLACE].dropna().iloc[0]
year_text = "–".join(sorted({str(table[DATE].dt.year.min()), str(table[DATE].dt.year.max())}))

title = f"Daylight and Twilight in {place} · area-daylight-twilight · python · altair · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

chart = (
    alt.Chart(bands)
    .mark_rect(strokeWidth=0.6)
    .encode(
        x=alt.X(
            "day",
            type="temporal",
            title=f"{DATE} ({year_text})",
            scale=alt.Scale(domain=[table[DATE].min().isoformat(), bands["next_day"].max().isoformat()]),
            axis=alt.Axis(format="%b", tickCount="month", labelAlign="left", labelOffset=4, grid=False),
        ),
        x2="next_day",
        y=alt.Y(
            "start",
            type="quantitative",
            title="Local clock time",
            scale=alt.Scale(domain=[0, DAY_HOURS], nice=False, zero=True),
            axis=alt.Axis(
                values=list(range(int(DAY_HOURS) + 1)),
                labelExpr="datum.value % 2 == 0 ? (datum.value < 10 ? '0' : '') + datum.value + ':00' : ''",
                grid=False,
            ),
        ),
        y2="end",
        color=alt.Color(
            "band", type="nominal", title="Sky", scale=band_scale, sort=BANDS, legend=alt.Legend(symbolType="square")
        ),
        stroke=alt.Stroke("band", type="nominal", scale=band_scale, legend=None),
        tooltip=[
            alt.Tooltip("day", type="temporal", title=DATE, format="%d %b %Y"),
            alt.Tooltip("band", type="nominal", title="Sky"),
            alt.Tooltip("from", type="nominal", title="From"),
            alt.Tooltip("to", type="nominal", title="To"),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle="Local clock time with daylight saving: every border steps by an hour on both change dates",
            fontSize=title_size,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            anchor="start",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=11,
        padding=8,
        symbolStrokeColor=INK_SOFT,
        symbolStrokeWidth=0.5,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
