""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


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
DISTANCE = "Distance from Harbor Point (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# A coastal line from the harbor up to the moors; expresses run first, and a local
# that an express would catch between stations waits at the station until it has passed.
station_km = {
    "Harbor Point": 0.0,
    "Pier Street": 5.5,
    "Seawall": 12.0,
    "Tidewater": 20.5,
    "Gull Rock": 27.0,
    "Lighthouse Bay": 36.5,
    "Storm Ridge": 45.0,
    "Saltmarsh": 52.0,
    "Fogbank": 61.5,
    "Windward": 69.0,
    "Observatory Hill": 79.5,
    "Highmoor": 88.0,
}
express_stops = {"Harbor Point", "Tidewater", "Lighthouse Bay", "Fogbank", "Highmoor"}
speed_kmh = {"express": 105, "local": 58}
dwell_min = {"express": 2, "local": 1}
headway_min = 3
names = list(station_km)
service_day = pd.Timestamp("2025-03-14")

rows = []
for direction, route, first_number, offset in (
    ("Inland, to Highmoor", names, 101, 0),
    ("Seaward, to Harbor Point", names[::-1], 201, 15),
):
    runs = [("express", 370 + offset + 60 * k) for k in range(5)]
    runs += [("local", 330 + offset + 30 * k) for k in range(10)]
    numbers = {start: first_number + i for i, (_, start) in enumerate(sorted(runs, key=lambda r: r[1]))}
    track = {}  # (from, to) -> list of (departure, arrival) already on this track
    for service, start in runs:
        trip = f"T{numbers[start]}"
        clock = start
        for i, here in enumerate(route):
            stops = service == "local" or here in express_stops
            arrival = clock
            if i == len(route) - 1:
                rows.append((trip, here, arrival, direction))
                break
            departure = arrival + (dwell_min[service] if stops and i > 0 else 0)
            ahead = route[i + 1]
            run = round(abs(station_km[ahead] - station_km[here]) / speed_kmh[service] * 60)
            moved = True
            while moved:
                moved = False
                for other_dep, other_arr in track.get((here, ahead), []):
                    crosses = (departure - other_dep) * (departure + run - other_arr) < 0
                    too_close = (
                        abs(departure - other_dep) < headway_min or abs(departure + run - other_arr) < headway_min
                    )
                    if crosses or too_close:
                        departure = max(departure, other_dep + headway_min, other_arr + headway_min - run)
                        moved = True
            track.setdefault((here, ahead), []).append((departure, departure + run))
            if i > 0 and (stops or departure > arrival):
                rows.append((trip, here, arrival, direction))
            rows.append((trip, here, departure, direction))
            clock = departure + run

df = pd.DataFrame(rows, columns=[TRIP, STATION, TIME, DIRECTION])
df[DISTANCE] = df[STATION].map(station_km)
df[TIME] = service_day + pd.to_timedelta(df[TIME], unit="min")
df = df[[TRIP, STATION, DISTANCE, TIME, DIRECTION]]

# Plot: reads only df and the constants above
stations = df.groupby(STATION, sort=False)[DISTANCE].first().dropna().sort_values()
station_labels = [f"{name}  {km:g}" for name, km in stations.items()]
directions = df[DIRECTION].dropna().unique().tolist()
span = stations.max() - stations.min()

title = "Coastal Line, Morning Service · line-marey-timetable · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot(df.sort_values([TRIP, TIME]), aes(x=TIME, y=DISTANCE, group=TRIP, color=DIRECTION))
    + geom_line(size=0.6, alpha=0.95)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=directions)
    + scale_x_datetime(date_breaks="1 hour", date_labels="%H:%M", expand=(0.01, 0))
    + scale_y_continuous(
        breaks=stations.tolist(),
        labels=station_labels,
        limits=(stations.min() - span * 0.02, stations.max() + span * 0.02),
        expand=(0, 0),
    )
    + guides(color=guide_legend(override_aes={"size": 2.0}))
    + labs(title=title, x=TIME, y=DISTANCE, color=DIRECTION)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        axis_ticks=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=title_size, weight="bold"),
        legend_position="top",
        legend_direction="horizontal",
        legend_box_spacing=0.02,
        legend_margin=2,
        legend_background=element_rect(fill=PAGE_BG, color="none"),
        legend_key=element_rect(fill=PAGE_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=8),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
