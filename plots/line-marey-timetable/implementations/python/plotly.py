""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import math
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per running sense of the line in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance from Museum Quay (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# An invented heritage railway from a city museum out to an excavation park, double track
line_stations = [
    ("Museum Quay", 0.0),
    ("Old Mint", 4.5),
    ("Kiln Fields", 11.0),
    ("Barrow Hill", 15.5),
    ("Roman Ford", 23.0),
    ("Mosaic Villa", 28.0),
    ("Hillfort Halt", 34.5),
    ("Abbey Ruins", 40.0),
    ("Standing Stones", 48.5),
    ("Necropolis Road", 53.0),
    ("Excavation Park", 61.0),
]
express_stops = {"Museum Quay", "Roman Ford", "Abbey Ruins", "Excavation Park"}
speed_kmh = {"local": 58, "express": 95}
dwell_min = {"local": 1, "express": 2}
headway_min = 3
service_day = pd.Timestamp("2026-06-14")

rows = []
for direction, route, first_local, first_express in [
    ("Southbound", line_stations, 6 * 60, 6 * 60 + 14),
    ("Northbound", line_stations[::-1], 6 * 60 + 8, 6 * 60 + 27),
]:
    trips = {f"{direction[0]}L{101 + i}": ("local", first_local + 30 * i) for i in range(10)}
    trips |= {f"{direction[0]}X{201 + i}": ("express", first_express + 60 * i) for i in range(5)}
    arrive = {trip: [start] for trip, (_, start) in trips.items()}
    depart = {trip: [] for trip in trips}
    stops = {trip: [kind == "local" or name in express_stops for name, _ in route] for trip, (kind, _) in trips.items()}
    for k in range(len(route) - 1):
        gap_km = abs(route[k + 1][1] - route[k][1])
        leave = {t: arrive[t][k] + (dwell_min[trips[t][0]] if 0 < k and stops[t][k] else 0) for t in trips}
        run = {t: math.ceil(gap_km / speed_kmh[trips[t][0]] * 60) for t in trips}
        conflict = True
        while conflict:
            conflict = False
            order = sorted(trips, key=lambda t: leave[t])
            for lead, follow in zip(order, order[1:], strict=False):
                if leave[follow] + run[follow] < leave[lead] + run[lead] + headway_min:
                    conflict = True
                    if 0 < k and stops[lead][k] and run[follow] < run[lead]:
                        leave[lead] = leave[follow] + headway_min  # the slow train waits to be overtaken here
                    else:
                        run[follow] = leave[lead] + run[lead] + headway_min - leave[follow]
                    break
        for t in trips:
            depart[t].append(leave[t])
            arrive[t].append(leave[t] + run[t])
    for trip in trips:
        for k, (name, km) in enumerate(route):
            times = [arrive[trip][k]] if k > 0 else []
            if k < len(route) - 1 and (k == 0 or depart[trip][k] > arrive[trip][k]):
                times.append(depart[trip][k])
            for minute in times:
                rows.append(
                    {
                        TRIP: trip,
                        STATION: name,
                        DISTANCE: km,
                        TIME: service_day + pd.Timedelta(minutes=minute),
                        DIRECTION: direction,
                    }
                )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
stations = df.groupby(STATION, sort=False)[DISTANCE].first().sort_values()
fig = go.Figure()
sense_color = {}  # a direction's colour follows the way its trips run along the line
for direction, direction_rows in df.groupby(DIRECTION, sort=False):
    trip_ends = direction_rows.sort_values(TIME).groupby(TRIP, sort=False)[DISTANCE].agg(["first", "last"])
    sense = np.sign((trip_ends["last"] - trip_ends["first"]).sum())
    color = IMPRINT_PALETTE[sense_color.setdefault(sense, len(sense_color))]
    for j, (_, trip_rows) in enumerate(direction_rows.groupby(TRIP, sort=False)):
        trip_rows = trip_rows.sort_values(TIME, kind="stable")
        fig.add_trace(
            go.Scatter(
                x=trip_rows[TIME],
                y=trip_rows[DISTANCE],
                mode="lines",
                name=str(direction),
                legendgroup=str(direction),
                showlegend=j == 0,
                line=dict(color=color, width=2),
                customdata=trip_rows[[TRIP, STATION]],
                hovertemplate=f"{TRIP} %{{customdata[0]}}<br>%{{customdata[1]}}<br>%{{x|%H:%M}}<extra></extra>",
            )
        )

time_pad = (df[TIME].max() - df[TIME].min()) * 0.02
km_pad = (stations.max() - stations.min()) * 0.03
title = "Museum Valley Heritage Line · line-marey-timetable · python · plotly · anyplot.ai"

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=150, r=130, t=50, b=60),
    title=dict(text=title, font=dict(size=round(16 * 67 / len(title)), color=INK), x=0.5, xanchor="center"),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(
        title=dict(text=TIME, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="date",
        tickformat="%H:%M",
        dtick=60 * 60 * 1000,
        range=[df[TIME].min() - time_pad, df[TIME].max() + time_pad],
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        showline=True,
        linecolor=INK_SOFT,
        zeroline=False,
        ticks="",
    ),
    yaxis=dict(
        title=dict(text=DISTANCE, font=dict(size=12, color=INK), standoff=8),
        tickfont=dict(size=10, color=INK_SOFT),
        tickmode="array",
        tickvals=stations.to_numpy(),
        ticktext=[f"{name} · {km:g}" for name, km in stations.items()],
        range=[stations.max() + km_pad, stations.min() - km_pad],
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        showline=True,
        linecolor=INK_SOFT,
        zeroline=False,
        ticks="",
    ),
    legend=dict(
        title=dict(text=DIRECTION, font=dict(size=11, color=INK)),
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        x=1.02,
        xanchor="left",
        y=1.0,
        yanchor="top",
    ),
    hovermode="closest",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
