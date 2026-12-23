""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per direction in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance along the line (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# An invented scenic lake-and-mountain tourist railway with two tracks
stations = [
    ("Port Elmsby", 0.0),
    ("Harbour Promenade", 3.2),
    ("Willow Bay", 8.5),
    ("Old Mill", 15.0),
    ("Lakeview Spa", 19.8),
    ("Cedar Falls", 27.4),
    ("Pine Hollow", 34.0),
    ("Eagle Ridge", 39.5),
    ("Alpine Village", 47.8),
    ("Snowfield Lodge", 53.1),
    ("Glacier Summit", 61.0),
]
express_stops = {"Port Elmsby", "Lakeview Spa", "Alpine Village", "Glacier Summit"}
service_day = pd.Timestamp("2026-07-18")
rows = []
passes = {"Northbound": [], "Southbound": []}  # express (station index, pass/departure minute)

for direction, first, offset in [("Northbound", 1, 0), ("Southbound", 2, 25)]:
    route = stations if direction == "Northbound" else stations[::-1]
    # Panorama expresses (82 km/h, three stops) are planned first and have priority
    for k, start in enumerate(range(6 * 60 + 12 + offset, 13 * 60, 120)):
        trip, minute, times = f"X{first}{k + 1:02d}", float(start), []
        for i, (name, km) in enumerate(route):
            if i > 0:
                minute += abs(km - route[i - 1][1]) / 82 * 60
            rows.append((trip, name, km, minute, direction))
            if name in express_stops and 0 < i < len(route) - 1:
                minute += 3
                rows.append((trip, name, km, minute, direction))
            times.append(minute)
        passes[direction].append(times)
    # Stopping trains (48 km/h, one minute at every station) wait where an express overtakes them
    for k, start in enumerate(range(6 * 60 + offset, 13 * 60, 60)):
        trip, minute = f"R{first}{k + 1:02d}", float(start)
        for i, (name, km) in enumerate(route):
            if i > 0:
                minute += abs(km - route[i - 1][1]) / 48 * 60
                rows.append((trip, name, km, minute, direction))
            if i == len(route) - 1:
                break
            departure = minute + (1 if i > 0 else 0)
            run = abs(route[i + 1][1] - km) / 48 * 60
            for ex in passes[direction]:
                if ex[i] > departure - 2 and ex[i + 1] < departure + run + 2:
                    departure = ex[i] + 2
            if departure > minute:
                if i == 0:
                    rows.append((trip, name, km, minute, direction))
                minute = departure
                rows.append((trip, name, km, minute, direction))
            elif i == 0:
                rows.append((trip, name, km, minute, direction))

df = pd.DataFrame(rows, columns=[TRIP, STATION, DISTANCE, TIME, DIRECTION])
df[TIME] = service_day + pd.to_timedelta(df[TIME].round(), unit="min")

# Plot: reads only df and the constants above
df = df.sort_values([TRIP, TIME], kind="stable")
station_axis = df.groupby(STATION, sort=False)[DISTANCE].first().sort_values()
first_hour = df[TIME].min().floor("h")
last_hour = df[TIME].max().ceil("h")
hour_breaks = pd.date_range(first_hour, last_hour, freq="h")
directions = list(dict.fromkeys(df[DIRECTION]))
span = station_axis.max() - station_axis.min()

title = "Lakeshore Scenic Railway · line-marey-timetable · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))

plot = (
    ggplot(df, aes(x=TIME, y=DISTANCE, group=TRIP, color=DIRECTION))
    + geom_path(
        size=0.9,
        alpha=0.9,
        tooltips=layer_tooltips()
        .title(f"@{{{TRIP}}}")
        .line(f"@{{{STATION}}}")
        .line(f"@{{{TIME}}}")
        .line(f"@{{{DIRECTION}}}"),
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=directions)
    + scale_x_datetime(breaks=list(hour_breaks), format="%H:%M", limits=[first_hour, last_hour], expand=[0.02, 0])
    + scale_y_continuous(
        breaks=station_axis.tolist(),
        labels=station_axis.index.tolist(),
        limits=[station_axis.min() - 0.01 * span, station_axis.max() + 0.01 * span],
        expand=[0, 0],
    )
    + labs(title=title, x=TIME, y=f"{STATION} · {DISTANCE}", color=DIRECTION)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID, size=0.4),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_text_x=element_text(color=INK_SOFT, size=10, angle=0),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position="top",
        legend_justification="right",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
