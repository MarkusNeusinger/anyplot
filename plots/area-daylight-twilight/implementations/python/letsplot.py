"""anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the bands fill the whole panel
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


# Constants: the bands from dark to light, each named with the sun altitude that bounds it
BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]
DAY_HOURS = 24  # the y-axis spans one whole day of clock time

# Columns: set these to your table's column names
DATE = "Date"  # role: date
ASTRONOMICAL_DAWN = "Astronomical dawn (h)"  # role: astronomical_dawn
NAUTICAL_DAWN = "Nautical dawn (h)"  # role: nautical_dawn
CIVIL_DAWN = "Civil dawn (h)"  # role: civil_dawn
SUNRISE = "Sunrise (h)"  # role: sunrise
SUNSET = "Sunset (h)"  # role: sunset
CIVIL_DUSK = "Civil dusk (h)"  # role: civil_dusk
NAUTICAL_DUSK = "Nautical dusk (h)"  # role: nautical_dusk
ASTRONOMICAL_DUSK = "Astronomical dusk (h)"  # role: astronomical_dusk
PLACE = "Place"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sun_times.csv")
# Solar events for an edge-computing site in Helsinki, from the NOAA solar position equations,
# as local clock times in decimal hours (NaN when the sun never reaches that altitude)
latitude, longitude, zone = 60.17, 24.94, "Europe/Helsinki"
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
phi = np.radians(latitude)


def sun_event(altitude, side):
    """UTC hour of the sun crossing an altitude in the morning (side -1) or evening (side +1)."""
    utc_hour = np.full(len(days), 12 - longitude / 15 + side * 9)
    for _ in range(4):
        cent = (days.to_julian_date().to_numpy() + utc_hour / 24 - 2451545.0) / 36525
        mean_long = np.radians((280.46646 + cent * (36000.76983 + cent * 0.0003032)) % 360)
        anomaly = np.radians(357.52911 + cent * (35999.05029 - 0.0001537 * cent))
        ecc = 0.016708634 - cent * (0.000042037 + 0.0000001267 * cent)
        centre = (
            np.sin(anomaly) * (1.914602 - cent * (0.004817 + 0.000014 * cent))
            + np.sin(2 * anomaly) * (0.019993 - 0.000101 * cent)
            + np.sin(3 * anomaly) * 0.000289
        )
        node = np.radians(125.04 - 1934.136 * cent)
        app_long = mean_long + np.radians(centre - 0.00569 - 0.00478 * np.sin(node))
        obliquity = np.radians(
            23
            + (26 + (21.448 - cent * (46.815 + cent * (0.00059 - cent * 0.001813))) / 60) / 60
            + 0.00256 * np.cos(node)
        )
        decl = np.arcsin(np.sin(obliquity) * np.sin(app_long))
        y = np.tan(obliquity / 2) ** 2
        eq_time = 4 * np.degrees(
            y * np.sin(2 * mean_long)
            - 2 * ecc * np.sin(anomaly)
            + 4 * ecc * y * np.sin(anomaly) * np.cos(2 * mean_long)
            - 0.5 * y**2 * np.sin(4 * mean_long)
            - 1.25 * ecc**2 * np.sin(2 * anomaly)
        )
        cos_h = (np.sin(np.radians(altitude)) - np.sin(phi) * np.sin(decl)) / (np.cos(phi) * np.cos(decl))
        hour_angle = np.where(np.abs(cos_h) <= 1, np.degrees(np.arccos(np.clip(cos_h, -1, 1))), np.nan)
        utc_hour = np.where(
            np.isnan(hour_angle), utc_hour, (720 - 4 * longitude - eq_time + side * 4 * hour_angle) / 60
        )
    utc = (days + pd.to_timedelta(utc_hour, unit="h")).tz_localize("UTC").tz_convert(ZoneInfo(zone))
    clock = utc.hour + utc.minute / 60 + utc.second / 3600
    return np.where(np.isnan(hour_angle), np.nan, clock)


df = pd.DataFrame(
    {
        DATE: days,
        ASTRONOMICAL_DAWN: sun_event(-18, -1),
        NAUTICAL_DAWN: sun_event(-12, -1),
        CIVIL_DAWN: sun_event(-6, -1),
        SUNRISE: sun_event(-0.833, -1),
        SUNSET: sun_event(-0.833, 1),
        CIVIL_DUSK: sun_event(-6, 1),
        NAUTICAL_DUSK: sun_event(-12, 1),
        ASTRONOMICAL_DUSK: sun_event(-18, 1),
        PLACE: f"Helsinki ({zone})",
    }
)

# Plot: reads only df and the constants above
# Each band is a strip per day, painted from night outwards in: an inner band covers the outer one
levels = [
    (ASTRONOMICAL_DAWN, ASTRONOMICAL_DUSK),
    (NAUTICAL_DAWN, NAUTICAL_DUSK),
    (CIVIL_DAWN, CIVIL_DUSK),
    (SUNRISE, SUNSET),
]
day_start = pd.to_datetime(df[DATE])
day_end = day_start + pd.Timedelta(days=1)
last_day = day_end.max()
times = df[[col for pair in levels for col in pair]].apply(pd.to_numeric, errors="coerce")

strips = [pd.DataFrame({"start": day_start, "end": day_end, "low": 0.0, "high": DAY_HOURS, "band": BANDS[0]})]
for k, (dawn_col, dusk_col) in enumerate(levels):
    dawn, dusk = times[dawn_col], times[dusk_col]
    # A dusk before the dawn (or in the small hours) falls after midnight and continues on the next date
    wraps = dusk.notna() & (dusk < dawn.fillna(12.0))
    known = dawn.notna() | dusk.notna()
    low, high = dawn.fillna(0.0), dusk.where(dusk.notna() & ~wraps, DAY_HOURS)
    # With neither time, the sun stays above this altitude all day when a brighter band still has times
    inner = [times[col].notna() for pair in levels[k + 1 :] for col in pair]
    whole_day = ~known & pd.concat(inner, axis=1).any(axis=1) if inner else known & False
    band = BANDS[k + 1]
    strips += [
        pd.DataFrame(
            {"start": day_start[known], "end": day_end[known], "low": low[known], "high": high[known], "band": band}
        ),
        pd.DataFrame(
            {
                "start": day_end[wraps],
                "end": day_end[wraps] + pd.Timedelta(days=1),
                "low": 0.0,
                "high": dusk[wraps],
                "band": band,
            }
        ),
        pd.DataFrame(
            {"start": day_start[whole_day], "end": day_end[whole_day], "low": 0.0, "high": DAY_HOURS, "band": band}
        ),
    ]
rects = pd.concat(strips, ignore_index=True)
rects = rects[rects["start"] < last_day]
rects["band"] = pd.Categorical(rects["band"], categories=BANDS)
rects = rects.sort_values("band", kind="stable").astype({"band": str})

# The hover text names the clock times where each band is visible: paint the strips on a minute grid
# in drawing order, so an inner band takes over from the outer one, then read off the runs left
first_day = day_start.min()
owner = np.full(((last_day - first_day).days, 24 * 60), -1)
rect_day = (rects["start"] - first_day).dt.days.to_numpy()
rect_band = rects["band"].map(BANDS.index).to_numpy()
for d, b, lo, hi in zip(rect_day, rect_band, rects["low"], rects["high"], strict=True):
    owner[d, round(lo * 60) : round(hi * 60)] = b


def clock(minute):
    return f"{minute // 60:02d}:{minute % 60:02d}"


visible = {}
for d, row in enumerate(owner):
    edges = np.flatnonzero(np.diff(row)) + 1
    for lo, hi in zip(np.r_[0, edges], np.r_[edges, len(row)], strict=True):
        if row[lo] >= 0:
            visible.setdefault((d, BANDS[row[lo]]), []).append(f"{clock(lo)} to {clock(hi)}")
rects["visible"] = [" and ".join(visible.get((d, b), [])) for d, b in zip(rect_day, rects["band"], strict=True)]
rects["date"] = rects["start"].dt.strftime("%a %d %b %Y")

# Ordered steps of one ramp: night at the dark end, daylight at the light end in both themes
steps = np.linspace(1, 0, len(BANDS)) if THEME == "light" else np.linspace(0, 1, len(BANDS))
band_colors = dict(zip(BANDS, [ramp_color(SEQ_FIELDS, t) for t in steps], strict=True))
legend_order = BANDS[::-1]

year = day_start.dt.year.mode().iloc[0]
title = f"Daylight and Twilight, {df[PLACE].iloc[0]} {year} · area-daylight-twilight · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
month_starts = pd.date_range(day_start.min().to_period("M").to_timestamp(), last_day, freq="MS")

plot = (
    ggplot(rects)
    + geom_rect(
        aes(xmin="start", xmax="end", ymin="low", ymax="high", fill="band", color="band"),
        size=0.2,
        tooltips=layer_tooltips().title("@band").line("@date").line("visible @visible"),
    )
    + scale_fill_manual(values=band_colors, breaks=legend_order, name="Sun")
    + scale_color_manual(values=band_colors, breaks=legend_order, name="Sun")
    + scale_x_datetime(breaks=list(month_starts[:-1]), format="%b", limits=[day_start.min(), last_day], expand=[0, 0])
    + scale_y_continuous(
        limits=[0, DAY_HOURS],
        breaks=list(range(0, DAY_HOURS + 1, 2)),
        labels=[f"{h:02d}:00" for h in range(0, DAY_HOURS + 1, 2)],
        expand=[0, 0],
    )
    + labs(
        title=title,
        subtitle="When an off-grid edge node's solar panels see light, and when on-site maintenance has daylight",
        x="Day of the year",
        y="Local clock time (daylight saving shifts included)",
    )
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_ticks_x=element_line(color=INK_SOFT, size=0.6),
        axis_ticks_y=element_blank(),
        axis_ticks_length=6,
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=title_size, face="bold"),
        plot_subtitle=element_text(color=INK_SOFT, size=11),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_text_x=element_text(color=INK_SOFT, size=10, hjust=0),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_position="right",
        plot_margin=[16, 24, 12, 12],
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
