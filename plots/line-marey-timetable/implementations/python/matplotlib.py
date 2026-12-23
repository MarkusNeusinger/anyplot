""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MultipleLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per direction in data order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance from Riverside Terminal (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
stations = [
    ("Riverside Terminal", 0.0),
    ("Mill Street", 2.4),
    ("Old Market", 4.3),
    ("Central Station", 7.1),
    ("City Hall", 9.0),
    ("University", 12.2),
    ("General Hospital", 14.8),
    ("Parkview", 18.9),
    ("Stadium", 21.6),
    ("Eastfield", 26.4),
    ("Oakwood", 31.5),
    ("Hilltop", 38.0),
]
express_stops = {"Riverside Terminal", "Central Station", "University", "Parkview", "Eastfield", "Hilltop"}
headway = 2  # minutes between two trains entering or leaving the same track section
dwell = 1  # minutes a train stands at a station
speed = {"Express": 72.0, "Stopping": 46.0}  # km/h running speed between stations

trips = []
for direction, order, first in [("Northbound", stations, "N"), ("Southbound", stations[::-1], "S")]:
    services = [("Express", 6 * 60 + 6 + 30 * k) for k in range(6)] + [("Stopping", 6 * 60 + 15 * k) for k in range(12)]
    occupied = {}  # section index -> list of (enter, exit) minutes of trains already timetabled
    for number, (kind, start) in enumerate(services):
        rows, depart = [], start
        for i in range(len(order) - 1):
            run = int(round(abs(order[i + 1][1] - order[i][1]) / speed[kind] * 60))
            moved = True
            while moved:  # a slower train waits at the station until the section is clear
                moved = False
                for enter, leave in occupied.get(i, []):
                    if abs(depart - enter) < headway or (depart < enter and depart + run > leave - headway):
                        depart, moved = enter + headway, True
                    elif depart > enter and depart + run < leave + headway:
                        depart, moved = leave + headway - run, True
            occupied.setdefault(i, []).append((depart, depart + run))
            rows.append((order[i][0], order[i][1], depart))
            arrive = depart + run
            stops = kind == "Stopping" or order[i + 1][0] in express_stops
            rows.append((order[i + 1][0], order[i + 1][1], arrive))
            depart = arrive + (dwell if stops else 0)
        # an arrival row and a departure row per stop; a passed station keeps one row
        trip_id = f"{first}{100 + number}" + ("X" if kind == "Express" else "")
        seen = []
        for name, km, minute in rows:
            if seen and seen[-1][:3] == (name, km, minute):
                continue
            seen.append((name, km, minute))
        for name, km, minute in seen:
            trips.append((trip_id, name, km, pd.Timestamp("2026-03-09") + pd.Timedelta(minutes=minute), direction))
df = pd.DataFrame(trips, columns=[TRIP, STATION, DISTANCE, TIME, DIRECTION])

# Plot: reads only df and the constants above
clock = pd.to_datetime(df[TIME])
hours = clock.dt.hour + clock.dt.minute / 60 + clock.dt.second / 3600
station_axis = df.dropna(subset=[DISTANCE]).drop_duplicates(STATION).sort_values(DISTANCE)
directions = list(df[DIRECTION].dropna().unique())
colors = {d: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, d in enumerate(directions)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
for (_, direction), rows in df.groupby([TRIP, DIRECTION], sort=False):
    order = hours[rows.index].sort_values(kind="stable").index
    ax.plot(hours[order], rows.loc[order, DISTANCE], color=colors[direction], linewidth=1.1, alpha=0.9, zorder=3)

# Style: a light grid line at every station and every hour, behind the trips
ax.set_yticks(station_axis[DISTANCE], station_axis[STATION])
ax.xaxis.set_major_locator(MultipleLocator(1))
ax.xaxis.set_major_formatter(FuncFormatter(lambda h, _: f"{int(h) % 24:02d}:00"))
ax.set_xlim(np.floor(hours.min()), np.ceil(hours.max()))
pad = (station_axis[DISTANCE].max() - station_axis[DISTANCE].min()) * 0.02
ax.set_ylim(station_axis[DISTANCE].min() - pad, station_axis[DISTANCE].max() + pad)
ax.grid(True, color=INK, alpha=0.12, linewidth=0.6, zorder=0)
ax.set_axisbelow(True)

km_axis = ax.secondary_yaxis("right")
km_axis.set_yticks(station_axis[DISTANCE], [f"{km:g}" for km in station_axis[DISTANCE]])
km_axis.set_ylabel(DISTANCE, fontsize=10, color=INK)
km_axis.tick_params(labelsize=8, colors=INK_SOFT, length=0)
km_axis.spines["right"].set_visible(False)

ax.set_title("line-marey-timetable · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(STATION, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)

handles = [Line2D([], [], color=colors[d], linewidth=2.5, label=d) for d in directions]
leg = ax.legend(
    handles=handles,
    title=DIRECTION,
    fontsize=8,
    title_fontsize=8,
    ncol=len(handles),
    loc="upper right",
    bbox_to_anchor=(1.0, -0.07),
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

fig.subplots_adjust(left=0.175, right=0.9, top=0.92, bottom=0.17)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
