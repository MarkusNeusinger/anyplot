"""anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: pygal | Python 3.14
Quality: pending | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.18)" if THEME == "light" else "rgba(240,239,232,0.18)"

# Imprint palette: one color per direction, in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance along line (scale km)"  # role: distance_km
TIME = "Fast-clock time"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("operating_session.csv")
# A model railway club's operating session: a double-track main line run to a fast clock,
# with a stopping train and an express each hour in both directions.
np.random.seed(42)
stations = [
    "Kingsmere",
    "Brookfield Halt",
    "Elm Cross",
    "Fenwick",
    "Millbridge",
    "Hollow Lane",
    "Oakridge",
    "Stonebury",
    "Wrenford",
    "Harbor Point",
]
km = [0.0, 4.2, 9.8, 13.1, 19.5, 26.0, 29.4, 35.7, 41.0, 48.3]
express_stops = {"Kingsmere", "Fenwick", "Millbridge", "Stonebury", "Harbor Point"}
headway = 3  # minutes a following train keeps behind the one ahead


def run(order, start, min_per_km, stops):
    """Arrival and departure minutes at each station of order, free running."""
    times, t = [], start
    for i, s in enumerate(order):
        if i > 0:
            t += abs(km[s] - km[order[i - 1]]) * min_per_km
        dwell = np.random.randint(1, 3) if stations[s] in stops and 0 < i < len(order) - 1 else 0
        times.append([round(t), round(t) + dwell])
        t = round(t) + dwell
    return times


rows, number = [], 101
for direction, order, offset in [("Southbound", list(range(10)), 0), ("Northbound", list(range(9, -1, -1)), 12)]:
    for hour in range(6, 12):
        stopper = run(order, hour * 60 + offset, 1.3, set(stations))
        express = run(order, hour * 60 + offset + 24, 0.72, express_stops)
        # The stopper waits in the station loop where the express would catch it on the next section
        for k in range(len(order) - 1):
            if express[k + 1][0] < stopper[k + 1][0] + headway:
                hold = express[k][1] + headway - stopper[k][1]
                stopper[k][1] += hold
                for later in stopper[k + 1 :]:
                    later[0] += hold
                    later[1] += hold
                break
        for times, stops in [(stopper, set(stations)), (express, express_stops)]:
            trip = f"T{number}"
            number += 1
            for i, s in enumerate(order):
                arr, dep = times[i]
                events = [arr, dep] if dep > arr else [arr]
                for t in events:
                    rows.append(
                        [trip, stations[s], km[s], pd.Timestamp("2026-03-14") + pd.Timedelta(minutes=t), direction]
                    )
df = pd.DataFrame(rows, columns=[TRIP, STATION, DISTANCE, TIME, DIRECTION])

# Plot: reads only df and the constants above
clock = pd.to_datetime(df[TIME], errors="coerce")
minute = clock.dt.hour * 60 + clock.dt.minute + clock.dt.second / 60
directions = df[DIRECTION].drop_duplicates().tolist()

first_hour = int(np.floor(minute.min() / 60))
last_hour = int(np.ceil(minute.max() / 60))
station_rows = df.dropna(subset=[STATION, DISTANCE]).drop_duplicates(STATION).sort_values(DISTANCE)

title = "Model Railway Operating Session · line-marey-timetable · python · pygal · anyplot.ai"
title_size = max(44, round(66 * min(1.0, 67 / len(title))))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=RULE,
    major_guide_stroke_color=RULE,
    guide_stroke_dasharray="0",
    major_guide_stroke_dasharray="0",
    colors=IMPRINT_PALETTE,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=4,
    stroke_opacity="0.9",
    opacity="0.9",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=TIME,
    y_title=DISTANCE,
    allow_interruptions=True,
    inverse_y_axis=True,
    show_x_guides=True,
    show_y_guides=True,
    show_dots=True,
    dots_size=3,
    xrange=(first_hour * 60, last_hour * 60),
    range=(station_rows[DISTANCE].min(), station_rows[DISTANCE].max()),
    x_labels=[h * 60 for h in range(first_hour, last_hour + 1)],
    x_value_formatter=lambda m: f"{int(m) // 60:02d}:{int(m) % 60:02d}",
    y_labels=[{"value": d, "label": s} for s, d in zip(station_rows[STATION], station_rows[DISTANCE], strict=True)],
    truncate_label=-1,
    truncate_legend=-1,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(directions),
    legend_box_size=36,
    margin=40,
    spacing=30,
)

# One series per direction; a None between trips breaks the line so each trip stays its own stringline
for direction in directions:
    points = []
    for trip, rows_of_trip in df[df[DIRECTION] == direction].groupby(TRIP, sort=False):
        order = minute[rows_of_trip.index].sort_values(kind="stable").index
        for i in order:
            if pd.isna(minute[i]) or pd.isna(df.at[i, DISTANCE]):
                points.append(None)
                continue
            points.append(
                {
                    "value": (float(minute[i]), float(df.at[i, DISTANCE])),
                    "label": f"{trip} · {df.at[i, STATION]} · {clock[i]:%H:%M}",
                }
            )
        points.append(None)
    chart.add(str(direction), points)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
