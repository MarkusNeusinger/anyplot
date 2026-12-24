"""anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp, fields stops: the bands fill the whole plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in zip(stops, stops[1:], strict=False) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants: light levels from night (0) to daylight (4), and the stacking order of the bands
BAND_NAMES = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]
# From 00:00 upward a day can still be sinking towards its darkest point, then rises to daylight
# and sinks again until 24:00; one slot per stretch keeps every day's bands in the same stack
LAYER_LEVELS = [4, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1, 0]
NIGHT_SLOT = LAYER_LEVELS.index(0)  # the darkest point of the night, where the bands turn to rise
TOP_LEVEL = len(BAND_NAMES) - 1
DAY_HOURS = 24  # the y-axis spans one whole clock day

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
# Bergen (60.39 N, 5.32 E), 2025, Europe/Oslo: sun events from a low-precision solar position
LAT, LON = 60.39, 5.32
J2000_OFFSET_DAYS = 9131.5  # 2025-01-01 00:00 UTC, in days after J2000.0 noon
zone = ZoneInfo("Europe/Oslo")
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
doy = days.day_of_year.to_numpy()
utc_offset_min = np.array([zone.utcoffset(datetime(d.year, d.month, d.day, 12)).total_seconds() / 60 for d in days])


def sun_event_utc(depression, morning):
    """UTC minutes of the day when the sun's center is `depression` degrees below the horizon."""
    minutes = np.full(len(doy), 720.0)
    phi = np.radians(LAT)
    for _ in range(4):
        # days since J2000.0 at the event; the low-precision solar position of the Astronomical
        # Almanac (about 0.01 degrees), which keeps the events within a minute at the equinoxes
        n = J2000_OFFSET_DAYS + (doy - 1) + minutes / 1440
        mean_lon = np.radians(280.460 + 0.9856474 * n)
        anomaly = np.radians(357.528 + 0.9856003 * n)
        ecliptic_lon = mean_lon + np.radians(1.915 * np.sin(anomaly) + 0.020 * np.sin(2 * anomaly))
        obliquity = np.radians(23.439 - 0.0000004 * n)
        decl = np.arcsin(np.sin(obliquity) * np.sin(ecliptic_lon))
        right_ascension = np.arctan2(np.cos(obliquity) * np.sin(ecliptic_lon), np.cos(ecliptic_lon))
        eqtime = 4 * np.degrees((mean_lon - right_ascension + np.pi) % (2 * np.pi) - np.pi)
        cos_h = (np.sin(np.radians(-depression)) - np.sin(phi) * np.sin(decl)) / (np.cos(phi) * np.cos(decl))
        hour_angle = np.degrees(np.arccos(np.where(np.abs(cos_h) <= 1, cos_h, np.nan)))
        minutes = 720 - 4 * LON - eqtime + (-4 if morning else 4) * hour_angle
    return minutes


events = {
    ASTRO_DAWN: (18, True),
    NAUTICAL_DAWN: (12, True),
    CIVIL_DAWN: (6, True),
    SUNRISE: (0.833, True),
    SUNSET: (0.833, False),
    CIVIL_DUSK: (6, False),
    NAUTICAL_DUSK: (12, False),
    ASTRO_DUSK: (18, False),
}
local_minutes = {
    column: np.round(sun_event_utc(depression, morning) + utc_offset_min) % 1440
    for column, (depression, morning) in events.items()
}
# A dusk and the next morning's dawn bound one darkness; on the date a band starts or stops, the
# per-date formula can find only one of the two, so the lone one is dropped
for dawn, dusk in (
    (ASTRO_DAWN, ASTRO_DUSK),
    (NAUTICAL_DAWN, NAUTICAL_DUSK),
    (CIVIL_DAWN, CIVIL_DUSK),
    (SUNRISE, SUNSET),
):
    lone = np.isnan(local_minutes[dawn][1:]) != np.isnan(local_minutes[dusk][:-1])
    local_minutes[dawn][1:][lone] = np.nan
    local_minutes[dusk][:-1][lone] = np.nan
df = pd.DataFrame(
    {DATE: days}
    | {
        column: [None if np.isnan(m) else f"{int(m // 60):02d}:{int(m % 60):02d}" for m in minutes]
        for column, minutes in local_minutes.items()
    }
)

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
event_levels = {
    ASTRO_DAWN: 1,
    NAUTICAL_DAWN: 2,
    CIVIL_DAWN: 3,
    SUNRISE: 4,
    SUNSET: 3,
    CIVIL_DUSK: 2,
    NAUTICAL_DUSK: 1,
    ASTRO_DUSK: 0,
}
hours = {}
for column in event_levels:
    clock = pd.to_datetime(df[column].astype("string"), format="%H:%M", errors="coerce")
    hours[column] = (clock.dt.hour + clock.dt.minute / 60).to_numpy(dtype=float)
    if column in (SUNSET, CIVIL_DUSK, NAUTICAL_DUSK, ASTRO_DUSK):
        # a dusk before noon falls after midnight and belongs to the next date's lower edge
        hours[column] = np.where(hours[column] < DAY_HOURS / 2, hours[column] + DAY_HOURS, hours[column])

# Each day's events, its neighbours' shifted by a day, give the light level at every clock time
n_days = len(df)
layers = np.zeros((len(LAYER_LEVELS), n_days))
for i in range(n_days):
    timeline = sorted(
        (hours[column][j] + DAY_HOURS * (j - i), level)
        for column, level in event_levels.items()
        for j in (i - 1, i, i + 1)
        if 0 <= j < n_days and np.isfinite(hours[column][j])
    )
    if not timeline:
        layers[NIGHT_SLOT, i] = DAY_HOURS
        continue
    runs = [(-np.inf, max(timeline[0][1] - 1, 0))]  # before the first known event (the first date)
    for t, level in timeline:
        if not runs or level != runs[-1][1]:
            runs.append((t, level))
    # Each run of one light level becomes a falling or rising piece. A twilight run that turns
    # back before reaching night or daylight (a summer night without night) is split at its
    # midpoint, also across 00:00, so the skipped bands shrink to zero at the darkest point
    # instead of a stack slot jumping to another clock time from one day to the next
    pieces = []
    for k, (start, level) in enumerate(runs):
        end = runs[k + 1][0] if k + 1 < len(runs) else np.inf
        prev_level = runs[k - 1][1] if k > 0 else None
        next_level = runs[k + 1][1] if k + 1 < len(runs) else None
        rising = next_level is not None and next_level > level
        if prev_level is not None and next_level is not None and 0 < level < TOP_LEVEL:
            if prev_level > level < next_level:
                pieces += [(start, (start + end) / 2, level, False), ((start + end) / 2, end, level, True)]
                continue
            if prev_level < level > next_level:
                pieces += [(start, (start + end) / 2, level, True), ((start + end) / 2, end, level, False)]
                continue
        pieces.append((start, end, level, rising))
    pieces = [piece for piece in pieces if piece[1] > 0 and piece[0] < DAY_HOURS]
    slot, prev_level = None, None
    for start, end, level, rising in pieces:
        if slot is None:
            slot = LAYER_LEVELS.index(level, NIGHT_SLOT if rising else 0)
        else:
            slot = LAYER_LEVELS.index(level, slot + (level == prev_level))
        layers[slot, i] += min(end, DAY_HOURS) - max(start, 0)
        prev_level = level

# Band colours: steps of one ramp, night at its dark end and daylight at its light end in both themes
step = {level: level / TOP_LEVEL if THEME == "dark" else 1 - level / TOP_LEVEL for level in range(len(BAND_NAMES))}
layer_colors = [ramp_color(SEQ_FIELDS, step[level]) for level in LAYER_LEVELS]

TICK_LENGTH = 22

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=layer_colors,
    opacity="1",
    opacity_hover="0.85",
    title_font_size=48,  # 66 scaled by 67 / 93 for the long title
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
)

title = "Bergen, Norway 2025 · Europe/Oslo time · area-daylight-twilight · python · pygal · anyplot.ai"
chart = pygal.StackedLine(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"{DATE} ({dates.dt.year.iloc[0]})",
    y_title="Local clock time (CET / CEST)",
    fill=True,
    show_dots=False,
    stroke_style={"width": 0},
    range=(0, DAY_HOURS),
    include_x_axis=True,
    y_labels=[{"value": h, "label": f"{h:02d}:00"} for h in range(0, DAY_HOURS + 1, 2)],
    show_y_guides=False,
    show_x_guides=False,
    show_minor_x_labels=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=40,
    margin_right=60,
    spacing=30,
    truncate_legend=-1,
    truncate_label=-1,
)
chart.x_labels = [d.strftime("%b") if d.day == 1 else d.strftime("%b %d") for d in dates]
chart.x_labels_major = [d.strftime("%b") for d in dates if d.day == 1]

# Only the upper occurrence of each band is named, so the legend reads daylight → night
first_named = len(LAYER_LEVELS) - len(BAND_NAMES)
for slot, level in enumerate(LAYER_LEVELS):
    chart.add(BAND_NAMES[level] if slot >= first_named else None, [round(v, 3) for v in layers[slot]])


# Month ticks: pygal draws a month label's guide behind the bands, so it becomes a short tick
# below the plot instead, and the label moves down to make room for it
def month_ticks(tree):
    for guides in tree.iterfind(".//{*}g[@class='guides']"):
        path, text = guides.find("{*}path"), guides.find("{*}text")
        if path is None or text is None:
            continue
        x, height = path.get("d").split()[0][1:], path.get("d").split()[-1][1:]
        path.set("d", f"M{x} {height} v{TICK_LENGTH}")
        path.set("style", f"stroke:{INK_MUTED};stroke-width:4;stroke-dasharray:none;opacity:1")
        text.set("y", str(float(text.get("y")) + TICK_LENGTH))
    return tree


chart.add_xml_filter(month_ticks)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
