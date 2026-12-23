""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per direction in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance from Highmoor (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# A double-track rural line from the dairy uplands down to the river port, morning service.
# Stopping trains call everywhere and wait at a station whenever a market express would
# catch them on the next section, so same-direction trains pass only at stations.
stations = [
    ("Highmoor Dairy", 0.0),
    ("Clover Halt", 6.5),
    ("Oatridge", 11.0),
    ("Orchard Lane", 19.5),
    ("Granary Junction", 27.0),
    ("Barleycross", 33.0),
    ("Hopfield", 41.5),
    ("Millford", 46.0),
    ("Cheesewick", 55.5),
    ("Beetham", 63.0),
    ("Produce Market", 68.5),
    ("Riverport Quay", 78.0),
]
express_stops = {"Highmoor Dairy", "Granary Junction", "Cheesewick", "Produce Market", "Riverport Quay"}
speed_kmh = {"stopping": 58.0, "express": 105.0}
service_day = pd.Timestamp("2026-06-01")
dwell_min = 2
headway_min = 3
services = {
    "Southbound": [("stopping", 310 + 30 * k) for k in range(10)] + [("express", 355 + 60 * k) for k in range(5)],
    "Northbound": [("stopping", 300 + 30 * k) for k in range(10)] + [("express", 335 + 60 * k) for k in range(5)],
}
rows = []
trip_number = {"Southbound": 101, "Northbound": 102}
for direction, runs in services.items():
    route = stations if direction == "Southbound" else stations[::-1]
    runs = sorted(runs, key=lambda r: r[1])
    trips = []
    for kind, start in runs:
        trips.append({"id": f"T{trip_number[direction]}", "kind": kind, "time": start, "stops": []})
        trip_number[direction] += 2
    for k, (name, km) in enumerate(route):
        last = k == len(route) - 1
        for trip in trips:
            calls = trip["kind"] == "stopping" or name in express_stops
            trip["arr"] = trip["time"]
            trip["dep"] = trip["time"] + (dwell_min if calls and 0 < k and not last else 0)
            trip["calls"] = calls
        if not last:
            section = abs(route[k + 1][1] - km)
            for trip in trips:
                trip["run"] = round(section / speed_kmh[trip["kind"]] * 60)
            held = True
            while held:
                held = False
                for slow in trips:
                    for fast in trips:
                        behind = fast is not slow and fast["dep"] >= slow["dep"]
                        if behind and fast["dep"] + fast["run"] <= slow["dep"] + slow["run"] and slow["calls"]:
                            slow["dep"] = fast["dep"] + headway_min
                            held = True
        for trip in trips:
            times = [trip["arr"], trip["dep"]] if trip["dep"] > trip["arr"] else [trip["arr"]]
            for minute in times:
                rows.append((trip["id"], name, km, service_day + pd.Timedelta(minutes=minute), direction))
            if not last:
                trip["time"] = trip["dep"] + trip["run"]
df = pd.DataFrame(rows, columns=[TRIP, STATION, DISTANCE, TIME, DIRECTION])

# Plot: reads only df and the constants above
df["clock"] = pd.to_datetime(df[TIME], errors="coerce")
df = df.sort_values([TRIP, "clock", DISTANCE], kind="stable")
station_km = df.groupby(STATION, sort=False)[DISTANCE].first().dropna().sort_values()
n_directions = df[DIRECTION].nunique()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Light grid: one line per station and per hour, behind the trips
for km in station_km:
    ax.axhline(km, color=INK, alpha=0.12, linewidth=0.6, zorder=0)
ax.xaxis.set_major_locator(mdates.HourLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
ax.xaxis.grid(True, alpha=0.15, linewidth=0.6, zorder=0)

sns.lineplot(
    data=df,
    x="clock",
    y=DISTANCE,
    hue=DIRECTION,
    units=TRIP,
    estimator=None,
    sort=False,
    palette=IMPRINT_PALETTE[:n_directions],
    linewidth=1.1,
    alpha=0.95,
    ax=ax,
    zorder=3,
)

# Stations on the distance axis at their real distance; north end at the top
ax.set_yticks(station_km.to_numpy(), station_km.index)
km_axis = ax.secondary_yaxis("right")
km_axis.set_yticks(station_km.to_numpy(), [f"{km:g} km" for km in station_km])
km_axis.tick_params(labelsize=7, colors=INK_SOFT, length=0)
km_axis.spines["right"].set_visible(False)
span = station_km.max() - station_km.min()
ax.set_ylim(station_km.max() + span * 0.02, station_km.min() - span * 0.02)
ax.set_xlim(df["clock"].min() - pd.Timedelta(minutes=5), df["clock"].max() + pd.Timedelta(minutes=5))

# Style
title = "Clover Valley Line, Morning Service · line-marey-timetable · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK)
ax.set_xlabel(TIME, fontsize=10, color=INK)
ax.set_ylabel(STATION, fontsize=10, color=INK)
km_axis.set_ylabel(DISTANCE, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, length=0)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.legend(
    title=DIRECTION,
    fontsize=8,
    title_fontsize=8,
    loc="upper right",
    bbox_to_anchor=(1.0, -0.07),
    ncol=n_directions,
    frameon=True,
    borderaxespad=0,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
