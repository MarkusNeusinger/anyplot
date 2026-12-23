""" anyplot.ai
area-daylight-twilight: Daylight and Twilight Chart over the Year
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.ticker import FixedLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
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
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# Constants
BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"]
STEP_HOURS = 2 / 60  # height of one heatmap row: two minutes of clock time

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

# Data: replace this block with your own table, for example df = pd.read_csv("sun_times.csv")
# Sun times for a shopping street in Copenhagen (55.68 N, 12.57 E), NOAA solar equations
latitude, longitude, zone = 55.68, 12.57, "Europe/Copenhagen"
days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
events = {DATE: days}
for column, depression, sign in [
    (ASTRONOMICAL_DAWN, 18, -1),
    (NAUTICAL_DAWN, 12, -1),
    (CIVIL_DAWN, 6, -1),
    (SUNRISE, 0.833, -1),
    (SUNSET, 0.833, 1),
    (CIVIL_DUSK, 6, 1),
    (NAUTICAL_DUSK, 12, 1),
    (ASTRONOMICAL_DUSK, 18, 1),
]:
    when = days + pd.Timedelta(hours=12 - longitude / 15)
    for _ in range(2):  # evaluate the sun's position at the event itself
        gamma = 2 * np.pi / 365 * (when.day_of_year - 1 + (when.hour + when.minute / 60 - 12) / 24)
        eqtime = 229.18 * (
            0.000075
            + 0.001868 * np.cos(gamma)
            - 0.032077 * np.sin(gamma)
            - 0.014615 * np.cos(2 * gamma)
            - 0.040849 * np.sin(2 * gamma)
        )
        decl = (
            0.006918
            - 0.399912 * np.cos(gamma)
            + 0.070257 * np.sin(gamma)
            - 0.006758 * np.cos(2 * gamma)
            + 0.000907 * np.sin(2 * gamma)
            - 0.002697 * np.cos(3 * gamma)
            + 0.00148 * np.sin(3 * gamma)
        )
        cos_h = (np.sin(np.radians(-depression)) - np.sin(np.radians(latitude)) * np.sin(decl)) / (
            np.cos(np.radians(latitude)) * np.cos(decl)
        )
        hour_angle = np.degrees(np.arccos(np.where(np.abs(cos_h) <= 1, cos_h, np.nan)))
        minutes_utc = 720 - 4 * longitude - eqtime + sign * 4 * np.nan_to_num(hour_angle, nan=180)
        when = days + pd.to_timedelta(minutes_utc, unit="min")
    local = when.tz_localize("UTC").tz_convert(zone)
    clock = local.hour + local.minute / 60 + local.second / 3600
    events[column] = np.where(np.isnan(hour_angle), np.nan, clock)
df = pd.DataFrame(events)

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
morning = df[[ASTRONOMICAL_DAWN, NAUTICAL_DAWN, CIVIL_DAWN, SUNRISE]].to_numpy(dtype=float)
evening = df[[ASTRONOMICAL_DUSK, NAUTICAL_DUSK, CIVIL_DUSK, SUNSET]].to_numpy(dtype=float)

# Unwrap clock times around midday: a dusk after midnight goes past 24 h, a dawn before it below 0 h
midday = pd.DataFrame((morning + evening) / 2).mean(axis=1).fillna(12).to_numpy()[:, None]
morning = np.where(morning > midday, morning - 24, morning)
evening = np.where(evening < midday, evening + 24, evening)

# An absent border with the inner band present means the band runs on through midnight on that side
for border, edge in ((morning, 0.0), (evening, 24.0)):
    for k in range(border.shape[1] - 2, -1, -1):
        border[:, k] = np.where(np.isnan(border[:, k]) & ~np.isnan(border[:, k + 1]), edge, border[:, k])

# Band level of every two-minute cell: how many nested bands contain it (0 = night ... 4 = daylight)
hours = np.arange(0, 24, STEP_HOURS) + STEP_HOURS / 2
t = hours[:, None, None]
inside = (
    ((t >= morning[None]) & (t < evening[None]))
    | (t < np.roll(evening, 1, axis=0)[None] - 24)  # previous day's dusk continuing after 00:00
    | (t >= np.roll(morning, -1, axis=0)[None] + 24)  # next day's dawn starting before 24:00
)
level = pd.DataFrame(inside.sum(axis=2), index=hours, columns=dates)

# Ordered steps of one ramp: night at the dark end, daylight at the light end in both themes
steps = np.linspace(1, 0, len(BANDS)) if THEME == "light" else np.linspace(0, 1, len(BANDS))
band_colors = ListedColormap([imprint_seq(s) for s in steps])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.heatmap(
    level,
    cmap=band_colors,
    vmin=-0.5,
    vmax=len(BANDS) - 0.5,
    xticklabels=False,
    yticklabels=False,
    rasterized=True,
    cbar_kws={"ticks": np.arange(len(BANDS)), "pad": 0.02, "aspect": 30},
    ax=ax,
)
ax.invert_yaxis()

# Axes: months along x, 00:00 to 24:00 with hour ticks along y
month_starts = np.flatnonzero(dates.dt.is_month_start.to_numpy())
ax.set_xticks(month_starts, dates.iloc[month_starts].dt.strftime("%b"), ha="left")
ax.set_yticks(np.arange(0, 25, 2) / STEP_HOURS, [f"{h:02d}:00" for h in range(0, 25, 2)])
ax.yaxis.set_minor_locator(FixedLocator(np.arange(0, 25) / STEP_HOURS))
ax.tick_params(axis="both", labelsize=8, length=3, colors=INK_SOFT, labelrotation=0)
ax.tick_params(axis="y", which="minor", length=2, color=INK_SOFT)
ax.set_xlabel(f"{DATE} ({dates.dt.year.iloc[0]})", fontsize=10)
ax.set_ylabel("Local clock time (CET / CEST)", fontsize=10)

title = "Copenhagen, Europe/Copenhagen · area-daylight-twilight · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK)

colorbar = ax.collections[0].colorbar
colorbar.set_ticklabels(BANDS)
colorbar.ax.tick_params(labelsize=8, length=0, colors=INK_SOFT)
colorbar.outline.set_visible(False)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
