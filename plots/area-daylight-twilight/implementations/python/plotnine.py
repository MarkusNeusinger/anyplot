""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the bands fill the whole panel
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
# Position of the dark end of the ramp: 1 on the light theme, 0 on the dark theme
DARK_END = 1.0 if THEME == "light" else 0.0

# Constants
HOURS_PER_DAY = 24
BAND_NAMES = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]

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

# Data: replace this block with your own table (local clock times in hours, NaN when the event
# does not occur), for example df = pd.read_csv("sun_times.csv", parse_dates=["Date"])
# A housing site in Trondheim, Norway: when crews have natural light and when site lighting is on
latitude, longitude, time_zone = 63.43, 10.39, "Europe/Oslo"
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
j2000_days = days.to_julian_date().to_numpy() - 2451545.0  # UTC midnight of each date
phi = np.radians(latitude)
sun_times = {DATE: days}
for altitude, dawn_col, dusk_col in [
    (-18.0, ASTRO_DAWN, ASTRO_DUSK),
    (-12.0, NAUTICAL_DAWN, NAUTICAL_DUSK),
    (-6.0, CIVIL_DAWN, CIVIL_DUSK),
    (-0.833, SUNRISE, SUNSET),
]:
    for column, side in [(dawn_col, -1.0), (dusk_col, 1.0)]:
        utc_days = 0.5 - longitude / 360 + np.zeros(len(days))
        for _ in range(4):  # low-precision solar position, refined at the event time itself
            n = j2000_days + utc_days
            mean_longitude = np.radians(280.460 + 0.9856474 * n)
            anomaly = np.radians(357.528 + 0.9856003 * n)
            ecliptic = mean_longitude + np.radians(1.915 * np.sin(anomaly) + 0.020 * np.sin(2 * anomaly))
            obliquity = np.radians(23.439 - 4e-7 * n)
            right_ascension = np.arctan2(np.cos(obliquity) * np.sin(ecliptic), np.cos(ecliptic))
            declination = np.arcsin(np.sin(obliquity) * np.sin(ecliptic))
            local_hour_angle = np.radians(280.46061837 + 360.98564736629 * n + longitude) - right_ascension
            cos_target = (np.sin(np.radians(altitude)) - np.sin(phi) * np.sin(declination)) / (
                np.cos(phi) * np.cos(declination)
            )
            target = side * np.arccos(np.where(np.abs(cos_target) <= 1, cos_target, np.nan))
            gap = np.angle(np.exp(1j * (target - local_hour_angle)))
            utc_days = utc_days + np.nan_to_num(gap) / (2 * np.pi * 1.00273791)
        event = (days + pd.to_timedelta(utc_days, unit="D")).tz_localize("UTC").tz_convert(time_zone)
        clock_hours = event.hour + event.minute / 60 + event.second / 3600
        sun_times[column] = np.where(np.isnan(target), np.nan, clock_hours)
df = pd.DataFrame(sun_times)

# Plot: reads only df and the constants above
# Each band from the darkest up covers the time from its dawn to its dusk; drawn in order,
# the brighter band sits inside the darker one. A dusk earlier than its own dawn falls after
# midnight and continues at 00:00 of the next date.
levels = [(ASTRO_DAWN, ASTRO_DUSK), (NAUTICAL_DAWN, NAUTICAL_DUSK), (CIVIL_DAWN, CIVIL_DUSK), (SUNRISE, SUNSET)]
# A level counts as crossed on a date only when both its dawn and its dusk occur
occurs = np.column_stack([(df[dawn].notna() & df[dusk].notna()).to_numpy() for dawn, dusk in levels])
day_start = pd.to_datetime(df[DATE]).dt.normalize()
half_day = pd.Timedelta(hours=12)
x_end = day_start.max() + half_day
# Each day's column reaches a little into the next one, so no seam shows between the columns
day_right = (day_start + half_day + pd.Timedelta(hours=6)).clip(upper=x_end)
rects = [pd.DataFrame({"xmin": day_start - half_day, "xmax": day_right, "ymin": 0.0, "ymax": HOURS_PER_DAY})]
rects[0]["band"] = BAND_NAMES[0]
for k, (dawn, dusk) in enumerate(levels):
    # A missing level is always passed when a brighter one occurs that day, never reached otherwise
    always_above = ~occurs[:, k] & (occurs[:, k + 1 :].any(axis=1) | ~occurs.any(axis=1))
    start = df[dawn].where(occurs[:, k], np.where(always_above, 0.0, np.nan))
    end = df[dusk].where(occurs[:, k], np.where(always_above, HOURS_PER_DAY, np.nan))
    end = end.where(end >= start, end + HOURS_PER_DAY)
    # The first dawn after nights that stayed above the level has no dusk of its own before it
    after_bright_night = occurs[:, k] & np.roll(always_above, 1) & (np.arange(len(df)) > 0)
    start = start.where(~after_bright_night, 0.0)
    segments = pd.DataFrame(
        {
            "xmin": pd.concat([day_start - half_day, day_start + half_day]),
            "xmax": pd.concat([day_right, (day_start + 3 * half_day + pd.Timedelta(hours=6)).clip(upper=x_end)]),
            "ymin": pd.concat([start, pd.Series(0.0, index=start.index)]),
            "ymax": pd.concat([end.clip(upper=HOURS_PER_DAY), end - HOURS_PER_DAY]),
        }
    )
    segments = segments[(segments["ymax"] > segments["ymin"]) & (segments["xmin"] <= day_start.max())]
    segments["band"] = BAND_NAMES[k + 1]
    rects.append(segments)
rects = pd.concat(rects, ignore_index=True)
rects["band"] = pd.Categorical(rects["band"], categories=BAND_NAMES)

# Ordered steps of the Imprint ramp: night at the dark end, daylight at the light end
ramp = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
steps = np.linspace(DARK_END, 1.0 - DARK_END, len(BAND_NAMES))
band_colors = dict(zip(BAND_NAMES, [to_hex(ramp(s)) for s in steps], strict=True))

year = day_start.dt.year.iloc[0]
title = f"Trondheim {year}, Europe/Oslo · area-daylight-twilight · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

# Rows are in band order, so one layer draws each brighter band over the darker one
plot = (
    ggplot(rects, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="band"))
    + geom_rect(color="none")
    + scale_fill_manual(values=band_colors, limits=BAND_NAMES, name="")
    + scale_x_datetime(
        date_breaks="1 month", date_labels="%b", expand=(0, 0), limits=(day_start.min() - half_day, x_end)
    )
    + scale_y_continuous(
        limits=(0, HOURS_PER_DAY),
        breaks=list(range(0, HOURS_PER_DAY + 1, 2)),
        minor_breaks=list(range(0, HOURS_PER_DAY + 1)),
        labels=[f"{h:02d}:00" for h in range(0, HOURS_PER_DAY + 1, 2)],
        expand=(0, 0),
    )
    + guides(fill=guide_legend(nrow=1))
    + labs(
        title=title,
        subtitle="Building-site light at 63.43° N: clock times shift one hour at the daylight saving changes",
        x="",
        y="Local clock time (Europe/Oslo)",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill="none", color="none"),
        panel_grid_major_x=element_line(color=PAGE_BG, size=0.3, alpha=0.35),
        panel_grid_major_y=element_line(color=PAGE_BG, size=0.3, alpha=0.35),
        panel_grid_minor=element_blank(),
        panel_ontop=True,
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(size=8, color=INK_SOFT, ha="left", margin={"t": 4}),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, weight="bold"),
        plot_subtitle=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
