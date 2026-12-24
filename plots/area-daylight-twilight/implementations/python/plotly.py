""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.18)" if THEME == "light" else "rgba(240,239,232,0.18)"

# Imprint palette (categorical; the bands below use the sequential fields ramp instead)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields: the bands fill the whole plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
BAND_NAMES = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]
BAND_DEPTHS = ["sun > 18° below", "18° – 12° below", "12° – 6° below", "6° – 0.8° below", "sun up"]
DAY_HOURS = 24


def ramp_color(stops, t):
    """Blend the (position, hex) stops linearly in sRGB at position t."""
    pos = [p for p, _ in stops]
    rgb = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for _, h in stops])
    r, g, b = (round(float(np.interp(t, pos, rgb[:, k]))) for k in range(3))
    return f"#{r:02X}{g:02X}{b:02X}"


def hhmm(hours):
    """Format clock hours (0–24) as HH:MM."""
    minutes = int(round(hours * 60))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def span(start, end):
    """Format two clock hours as HH:MM – HH:MM."""
    return f"{hhmm(start)} – {hhmm(end)}"


# Columns: set these to your table's column names
DATE = "Date"  # role: date
ASTRO_DAWN = "Astronomical dawn"  # role: astronomical_dawn
NAUTICAL_DAWN = "Nautical dawn"  # role: nautical_dawn
CIVIL_DAWN = "Civil dawn"  # role: civil_dawn
SUNRISE = "Sunrise"  # role: sunrise
SUNSET = "Sunset"  # role: sunset
CIVIL_DUSK = "Civil dusk"  # role: civil_dusk
NAUTICAL_DUSK = "Nautical dusk"  # role: nautical_dusk
ASTRO_DUSK = "Astronomical dusk"  # role: astronomical_dusk

# Data: replace this block with your own table, for example df = pd.read_csv("sun_times.csv")
# Outdoor hull-assembly yard in the Hamburg harbour, 2025, local clock time with daylight saving
LAT, LON, TIME_ZONE = 53.55, 9.99, "Europe/Berlin"
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
jd_midnight = days.to_julian_date().to_numpy()
events = {
    ASTRO_DAWN: (-18.0, -1),
    NAUTICAL_DAWN: (-12.0, -1),
    CIVIL_DAWN: (-6.0, -1),
    SUNRISE: (-0.833, -1),
    SUNSET: (-0.833, 1),
    CIVIL_DUSK: (-6.0, 1),
    NAUTICAL_DUSK: (-12.0, 1),
    ASTRO_DUSK: (-18.0, 1),
}
noon_utc = np.full(len(days), 720.0 - 4.0 * LON)
for _ in range(2):  # sun's position at solar noon (NOAA low-precision formulas)
    n = jd_midnight + noon_utc / 1440.0 - 2451545.0
    mean_lon = (280.460 + 0.9856474 * n) % 360.0
    anomaly = np.radians((357.528 + 0.9856003 * n) % 360.0)
    ecl_lon = np.radians(mean_lon + 1.915 * np.sin(anomaly) + 0.020 * np.sin(2 * anomaly))
    obliquity = np.radians(23.439 - 0.0000004 * n)
    declination = np.arcsin(np.sin(obliquity) * np.sin(ecl_lon))
    right_asc = np.degrees(np.arctan2(np.cos(obliquity) * np.sin(ecl_lon), np.cos(ecl_lon))) % 360.0
    noon_utc = 720.0 - 4.0 * LON - 4.0 * ((mean_lon - right_asc + 180.0) % 360.0 - 180.0)
clock_times = {}
for column, (altitude, side) in events.items():
    cos_hour = (np.sin(np.radians(altitude)) - np.sin(np.radians(LAT)) * np.sin(declination)) / (
        np.cos(np.radians(LAT)) * np.cos(declination)
    )
    hour_angle = np.degrees(np.arccos(np.where(np.abs(cos_hour) <= 1, cos_hour, np.nan)))
    utc_minutes = noon_utc + side * 4.0 * hour_angle
    local = (days.tz_localize("UTC") + pd.to_timedelta(utc_minutes, unit="min")).tz_convert(TIME_ZONE)
    wall_clock = local.tz_localize(None)  # clock reading, so the daylight saving jump stays in the data
    clock_times[column] = (wall_clock - wall_clock.normalize()).round("min")
df = pd.DataFrame({DATE: days, **clock_times})

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
clock = {col: pd.to_timedelta(df[col]).dt.total_seconds().to_numpy() / 3600 for col in df.columns if col != DATE}
pairs = [(ASTRO_DAWN, ASTRO_DUSK), (NAUTICAL_DAWN, NAUTICAL_DUSK), (CIVIL_DAWN, CIVIL_DUSK), (SUNRISE, SUNSET)]

# Steps of one ramp: night at the dark end, daylight at the light end, in both themes
steps = np.linspace(1, 0, len(BAND_NAMES)) if THEME == "light" else np.linspace(0, 1, len(BAND_NAMES))
band_colors = [ramp_color(SEQ_FIELDS, t) for t in steps]

# Unroll each border: a dusk before noon fell after midnight, a dawn after noon before it
unrolled = []
for dawn_col, dusk_col in pairs:
    dawn, dusk = clock[dawn_col], clock[dusk_col]
    unrolled.append(
        (np.where(dawn > DAY_HOURS / 2, dawn - DAY_HOURS, dawn), np.where(dusk < DAY_HOURS / 2, dusk + DAY_HOURS, dusk))
    )

# A band whose borders do not occur covers the whole day when a lighter band still has borders
# (the sun never sinks that low), and is empty otherwise (the sun never climbs that high)
regions = []
for level, (dawn, dusk) in enumerate(unrolled):
    occurs = ~np.isnan(dawn) & ~np.isnan(dusk)
    lighter = np.zeros(len(df), dtype=bool)
    for lighter_dawn, lighter_dusk in unrolled[level + 1 :]:
        lighter |= ~np.isnan(lighter_dawn) & ~np.isnan(lighter_dusk)
    whole_day = ~occurs & lighter
    lower = np.where(occurs, dawn, np.where(whole_day, 0.0, DAY_HOURS / 2))
    upper = np.where(occurs, dusk, np.where(whole_day, DAY_HOURS, DAY_HOURS / 2))
    regions.append((lower, upper, whole_day))

# Each value holds for its whole day: step lines, plus one closing step after the last date
x_steps = pd.concat([dates, dates.iloc[-1:] + pd.Timedelta(days=1)], ignore_index=True)


def extend(values):
    """Repeat the last day's value at the closing step."""
    return np.append(values, values[-1])


fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=x_steps,
        y=np.zeros(len(x_steps)),
        mode="lines",
        line={"width": 0, "shape": "hv"},
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=x_steps,
        y=np.full(len(x_steps), DAY_HOURS),
        mode="lines",
        line={"width": 0, "shape": "hv"},
        fill="tonexty",
        fillcolor=band_colors[0],
        name=f"{BAND_NAMES[0]} ({BAND_DEPTHS[0]})",
        legendgroup=BAND_NAMES[0],
        hoverinfo="skip",
    )
)

for level, (lower, upper, whole_day) in enumerate(regions, start=1):
    name = BAND_NAMES[level]
    main_low = np.clip(lower, 0, DAY_HOURS)
    main_high = np.clip(upper, 0, DAY_HOURS)
    # Slivers: a dusk past midnight continues at 00:00 of the next date, a dawn before midnight
    # starts on the evening of the previous date. After a day without the border (first night
    # again), the date's own dusk stands in for the missing one of the evening before.
    prev_upper = np.concatenate([upper[:1], upper[:-1]])
    prev_whole = np.concatenate([[True], whole_day[:-1]])
    after_midnight = np.clip(np.where(prev_whole, upper, prev_upper) - DAY_HOURS, 0, None)
    before_midnight = np.concatenate([np.clip(lower + DAY_HOURS, None, DAY_HOURS)[1:], [DAY_HOURS]])
    if level < len(pairs):
        # Twilight band: its morning part runs from the outer dawn to the next dawn, its evening
        # part from the next dusk to the outer dusk, each read straight from the clock times
        outer_dawn, outer_dusk = (clock[c] for c in pairs[level - 1])
        inner_dawn, inner_dusk = (clock[c] for c in pairs[level])
        hover_text = [
            f"{d:%d %b %Y}<br>{name}: "
            + (
                "all day"
                if whole
                else f"morning {span(od, idw)}, evening {span(idk, odk)}"
                if not np.isnan([od, idw, idk, odk]).any()
                else "none"
            )
            for d, whole, od, idw, idk, odk in zip(
                dates, whole_day, outer_dawn, inner_dawn, inner_dusk, outer_dusk, strict=True
            )
        ]
    else:
        hover_text = [
            f"{d:%d %b %Y}<br>{name}: "
            + (
                "all day"
                if hi - lo >= DAY_HOURS
                else f"{hhmm(lo % DAY_HOURS)} – {hhmm(hi % DAY_HOURS)}"
                if hi > lo
                else "none"
            )
            for d, lo, hi in zip(dates, lower, upper, strict=True)
        ]
    shapes = [
        (main_low, main_high, True, hover_text),
        (np.zeros(len(df)), after_midnight, False, None),
        (before_midnight, np.full(len(df), DAY_HOURS), False, None),
    ]
    for low, high, in_legend, text in shapes:
        fig.add_trace(
            go.Scatter(
                x=x_steps,
                y=extend(low),
                mode="lines",
                line={"width": 0, "shape": "hv"},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=x_steps,
                y=extend(high),
                mode="lines",
                line={"width": 0, "shape": "hv"},
                fill="tonexty",
                fillcolor=band_colors[level],
                name=f"{name} ({BAND_DEPTHS[level]})",
                legendgroup=name,
                showlegend=in_legend,
                text=None if text is None else extend(np.array(text, dtype=object)),
                hoverinfo="skip" if text is None else "text",
            )
        )

# Style — the descriptive prefix lengthens the title, so its fontsize scales down (67-char baseline)
title = "Hamburg Shipyard 2025, Europe/Berlin · area-daylight-twilight · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))
first_day, last_day = x_steps.iloc[0], x_steps.iloc[-1]
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 70, "r": 200, "t": 66, "b": 50},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "size": 10},
    title={
        "text": title,
        "font": {"size": title_size, "color": INK},
        "x": 0.01,
        "xanchor": "left",
        "subtitle": {
            "text": "Light for outdoor hull assembly at 53.55° N, 9.99° E · local clock time, daylight saving included",
            "font": {"size": 10, "color": INK_MUTED},
        },
    },
    xaxis={
        "title": {"text": f"{DATE} ({first_day:%Y})", "font": {"size": 12, "color": INK}},
        "range": [first_day, last_day],
        "dtick": "M1",
        "tickformat": "%b",
        "ticklabelmode": "period",
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "layer": "above traces",
        "showline": True,
    },
    yaxis={
        "title": {"text": "Local clock time (hh:mm)", "font": {"size": 12, "color": INK}},
        "range": [0, DAY_HOURS],
        "tickvals": list(range(0, DAY_HOURS + 1, 2)),
        "ticktext": [f"{h:02d}:00" for h in range(0, DAY_HOURS + 1, 2)],
        "minor": {"dtick": 1, "ticks": "outside", "ticklen": 3, "tickcolor": INK_SOFT, "showgrid": False},
        "ticks": "outside",
        "ticklen": 5,
        "tickcolor": INK_SOFT,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showline": True,
        "layer": "above traces",
        "zeroline": False,
    },
    legend={
        "title": {"text": "Light at the yard", "font": {"size": 11, "color": INK}},
        "traceorder": "reversed",
        "x": 1.02,
        "xanchor": "left",
        "y": 0.5,
        "yanchor": "middle",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
