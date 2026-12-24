""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-24
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, fields stops: the bands are ordered and fill the whole plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants: the five bands from dark to light, named by the sun's altitude
BANDS = [
    "Night (below −18°)",
    "Astronomical twilight (−18°)",
    "Nautical twilight (−12°)",
    "Civil twilight (−6°)",
    "Daylight (sun up)",
]
DAY_START, DAY_END = 0.0, 24.0  # the y-axis spans one clock day, 00:00 to 24:00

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
PLACE = "Place"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("twilight.csv")
# Uppsala, Sweden (59.86° N, 17.64° E), 2025: local clock times as "HH:MM:SS", empty when the event does not occur
lat, lon, tz = 59.86, 17.64, "Europe/Stockholm"
dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
jd_midnight = dates.to_julian_date().to_numpy()


def sun(jd):
    """Solar declination (rad) and equation of time (min) from the NOAA solar equations."""
    t = (jd - 2451545.0) / 36525
    l0 = np.radians((280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360)
    m = np.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    ecc = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    center = (
        np.sin(m) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + np.sin(2 * m) * (0.019993 - 0.000101 * t)
        + 0.000289 * np.sin(3 * m)
    )
    node = np.radians(125.04 - 1934.136 * t)
    lam = np.radians(np.degrees(l0) + center - 0.00569 - 0.00478 * np.sin(node))
    eps = np.radians(
        23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60 + 0.00256 * np.cos(node)
    )
    y = np.tan(eps / 2) ** 2
    eot = 4 * np.degrees(
        y * np.sin(2 * l0)
        - 2 * ecc * np.sin(m)
        + 4 * ecc * y * np.sin(m) * np.cos(2 * l0)
        - 0.5 * y**2 * np.sin(4 * l0)
        - 1.25 * ecc**2 * np.sin(2 * m)
    )
    return np.arcsin(np.sin(eps) * np.sin(lam)), eot


events = {}
for altitude, dawn_col, dusk_col in [
    (-18, ASTRO_DAWN, ASTRO_DUSK),
    (-12, NAUTICAL_DAWN, NAUTICAL_DUSK),
    (-6, CIVIL_DAWN, CIVIL_DUSK),
    (-0.833, SUNRISE, SUNSET),
]:
    for col, side in ((dawn_col, -1), (dusk_col, 1)):
        minutes_utc = np.full(len(dates), 720.0 - 4 * lon)
        for _ in range(3):  # re-evaluate the sun's position at the event itself
            decl, eot = sun(jd_midnight + minutes_utc / 1440)
            cos_ha = (np.sin(np.radians(altitude)) - np.sin(np.radians(lat)) * np.sin(decl)) / (
                np.cos(np.radians(lat)) * np.cos(decl)
            )
            minutes_utc = 720 - 4 * lon - eot + side * 4 * np.degrees(np.arccos(np.clip(cos_ha, -1, 1)))
        local = (dates.tz_localize("UTC") + pd.to_timedelta(minutes_utc, unit="min")).tz_convert(tz).round("min")
        events[col] = pd.Series(local.strftime("%H:%M:%S")).where(np.abs(cos_ha) <= 1)

df = pd.DataFrame(
    {
        DATE: dates,
        **{
            col: events[col]
            for col in [ASTRO_DAWN, NAUTICAL_DAWN, CIVIL_DAWN, SUNRISE, SUNSET, CIVIL_DUSK, NAUTICAL_DUSK, ASTRO_DUSK]
        },
        PLACE: f"Uppsala ({tz})",
    }
)

# Plot: reads only df and the constants above
day = pd.to_datetime(df[DATE])
levels = [(ASTRO_DAWN, ASTRO_DUSK), (NAUTICAL_DAWN, NAUTICAL_DUSK), (CIVIL_DAWN, CIVIL_DUSK), (SUNRISE, SUNSET)]

clock = {}
for col in [c for pair in levels for c in pair]:
    t = pd.to_datetime(df[col].astype("string"), format="mixed", errors="coerce")
    clock[col] = (t.dt.hour + t.dt.minute / 60 + t.dt.second / 3600).to_numpy(dtype=float)
dawn = np.column_stack([clock[a] for a, _ in levels])
dusk = np.column_stack([clock[b] for _, b in levels])
# a dusk after midnight belongs to the evening before; without a dawn, a dusk before noon is after midnight
dusk = np.where(dusk < np.where(np.isnan(dawn), DAY_END / 2, dawn), dusk + DAY_END, dusk)
has_times = ~np.isnan(dawn) & ~np.isnan(dusk)

# Band colors: steps of the ramp, night at the dark end and daylight at the light end in both themes
steps = np.linspace(1, 0, len(BANDS)) if THEME == "light" else np.linspace(0, 1, len(BANDS))
band_colors = [imprint_seq(s) for s in steps]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.075, right=0.985, top=0.9, bottom=0.27)

ax.fill_between(day, DAY_START, DAY_END, color=band_colors[0], linewidth=0)
for i in range(len(levels)):
    # A missing event with a brighter level still crossing means the sun never sinks this far: the band fills the day
    all_day = ~has_times[:, i] & np.isnan(dawn[:, i]) & np.isnan(dusk[:, i]) & has_times[:, i + 1 :].any(axis=1)
    # On the date a band starts or stops occurring, the missing end is the day's edge: one clean end
    lower = np.where(np.isnan(dawn[:, i]) & (all_day | ~np.isnan(dusk[:, i])), DAY_START, dawn[:, i])
    upper = np.where(np.isnan(dusk[:, i]) & (all_day | ~np.isnan(dawn[:, i])), DAY_END, dusk[:, i])
    ax.fill_between(day, lower, np.minimum(upper, DAY_END), color=band_colors[i + 1], linewidth=0, step="mid")
    # A dusk after midnight continues from 00:00 of the next date
    carried = np.r_[0.0, np.nan_to_num(upper[:-1] - DAY_END, nan=0.0)].clip(min=0)
    ax.fill_between(day, DAY_START, carried, color=band_colors[i + 1], linewidth=0, step="mid")

# Axes
ax.set_ylim(DAY_START, DAY_END)
ax.set_xlim(day.min(), day.max())
ax.yaxis.set_major_locator(MultipleLocator(3))
ax.yaxis.set_minor_locator(MultipleLocator(1))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):02d}:00"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.tick_params(axis="both", which="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.tick_params(axis="x", which="major", pad=3)
ax.set_axisbelow(False)
ax.grid(True, which="major", color=PAGE_BG, alpha=0.35, linewidth=0.5)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)

year = day.dt.year.min()
title = f"{df[PLACE].iloc[0]} {year} · area-daylight-twilight · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=10)
ax.set_xlabel(f"{DATE} ({year})", fontsize=10, color=INK)
ax.set_ylabel("Local clock time", fontsize=10, color=INK)

leg = ax.legend(
    handles=[
        Patch(facecolor=c, edgecolor=INK_SOFT, linewidth=0.4, label=b) for b, c in zip(BANDS, band_colors, strict=True)
    ][::-1],
    loc="upper center",
    bbox_to_anchor=(0.5, -0.17),
    ncol=3,
    fontsize=8,
    title="Sun position",
    title_fontsize=9,
    frameon=True,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
