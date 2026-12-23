""" anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per direction, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance from Harbour Terminus (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# An invented heritage line that carries concert-goers from the harbour to a summer music festival.
stations = [
    ("Harbour Terminus", 0.0),
    ("Lantern Street", 3.4),
    ("Conservatory", 6.1),
    ("Gallery Row", 12.8),
    ("Bandstand Park", 16.0),
    ("Mill Theatre", 24.5),
    ("Organ Works", 28.2),
    ("Chapel Cross", 37.0),
    ("Reed Valley", 41.3),
    ("Amphitheatre Halt", 52.6),
    ("Festival Grounds", 57.0),
]
names = [s for s, _ in stations]
km = np.array([d for _, d in stations])
express_stops = {"Harbour Terminus", "Conservatory", "Bandstand Park", "Chapel Cross", "Festival Grounds"}
speed_kmh = {"stopping": 62.0, "express": 96.0}
dwell_min = {"stopping": 1.0, "express": 2.0}
headway_min = 2.0
service_day = pd.Timestamp("2026-07-18")

# (direction, service, first departure in minutes after midnight, interval, count)
patterns = [
    ("Southbound", "stopping", 6 * 60 + 5, 30, 10),
    ("Southbound", "express", 6 * 60 + 20, 60, 5),
    ("Northbound", "stopping", 6 * 60 + 0, 30, 10),
    ("Northbound", "express", 6 * 60 + 40, 60, 5),
]

rows = []
scheduled = {"Southbound": [], "Northbound": []}  # per direction: list of (arr, dep) arrays along the run
trip_no = 101
# Expresses are timed first; each stopping train then waits at a station until a faster train has passed
for service in ("express", "stopping"):
    for direction, kind, first, interval, count in patterns:
        if kind != service:
            continue
        order = list(range(len(km))) if direction == "Southbound" else list(range(len(km)))[::-1]
        for k in range(count):
            arr = np.zeros(len(order))
            dep = np.zeros(len(order))
            arr[0] = dep[0] = first + k * interval
            for j in range(1, len(order)):
                stops = kind == "stopping" or names[order[j]] in express_stops
                run = abs(km[order[j]] - km[order[j - 1]]) / speed_kmh[kind] * 60
                arr[j] = dep[j - 1] + run
                # A faster train behind may not pass between stations: hold this one at the previous station
                for other_arr, other_dep in scheduled[direction]:
                    if other_dep[j - 1] > dep[j - 1] and other_arr[j] < arr[j] + headway_min:
                        dep[j - 1] = other_dep[j - 1] + headway_min
                        arr[j] = dep[j - 1] + run
                last = j == len(order) - 1
                dep[j] = arr[j] + (dwell_min[kind] if stops and not last else 0.0)
            scheduled[direction].append((arr, dep))
            trip = f"{'S' if direction == 'Southbound' else 'N'}{trip_no}"
            trip_no += 1
            for j, idx in enumerate(order):
                if kind == "express" and names[idx] not in express_stops:
                    continue
                for minute in sorted({arr[j], dep[j]}) if 0 < j < len(order) - 1 else [arr[j]]:
                    rows.append(
                        {
                            TRIP: trip,
                            STATION: names[idx],
                            DISTANCE: km[idx],
                            TIME: service_day + pd.Timedelta(minutes=round(minute)),
                            DIRECTION: direction,
                        }
                    )
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
station_axis = df.groupby(STATION, sort=False)[DISTANCE].first().sort_values()
station_km = [float(v) for v in station_axis.to_numpy()]
station_names = list(station_axis.index.astype(str))
quoted_names = ", ".join("'" + n.replace("\\", "\\\\").replace("'", "\\'") + "'" for n in station_names)
label_expr = f"[{quoted_names}][indexof({station_km}, datum.value)] + '  ' + format(datum.value, '.1f')"
directions = list(df[DIRECTION].dropna().unique())
hours = pd.date_range(df[TIME].min().floor("h"), df[TIME].max().ceil("h"), freq="h")
hour_ticks = [alt.DateTime(year=h.year, month=h.month, date=h.day, hours=h.hour) for h in hours]

title = "Festival Line Morning Service · line-marey-timetable · python · altair · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))

trips = (
    alt.Chart(df)
    .mark_line(strokeWidth=1.6, strokeCap="round", strokeJoin="round")
    .encode(
        x=alt.X(
            TIME.translate(ESCAPE),
            type="temporal",
            title=TIME,
            scale=alt.Scale(domain=[hour_ticks[0], hour_ticks[-1]], nice=False),
            axis=alt.Axis(format="%H:%M", values=hour_ticks, labelPadding=6),
        ),
        y=alt.Y(
            DISTANCE.translate(ESCAPE),
            type="quantitative",
            title=f"Station · {DISTANCE}",
            scale=alt.Scale(reverse=True, domain=[min(station_km), max(station_km)], nice=False),
            axis=alt.Axis(values=station_km, labelExpr=label_expr, labelPadding=6),
        ),
        color=alt.Color(
            DIRECTION.translate(ESCAPE),
            type="nominal",
            title=DIRECTION,
            sort=directions,
            scale=alt.Scale(domain=directions, range=IMPRINT_PALETTE),
        ),
        detail=alt.Detail(TRIP.translate(ESCAPE), type="nominal"),
        order=alt.Order(TIME.translate(ESCAPE), type="temporal"),
        tooltip=[
            alt.Tooltip(TRIP.translate(ESCAPE), title=TRIP),
            alt.Tooltip(STATION.translate(ESCAPE), title=STATION),
            alt.Tooltip(TIME.translate(ESCAPE), type="temporal", format="%H:%M", title=TIME),
            alt.Tooltip(DIRECTION.translate(ESCAPE), title=DIRECTION),
        ],
    )
)

chart = (
    trips.properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight=600, anchor="start", offset=12),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domain=False,
        ticks=False,
        grid=True,
        gridColor=INK,
        gridOpacity=0.12,
        gridWidth=0.6,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_title(color=INK)
    .configure_legend(
        orient="top",
        direction="horizontal",
        offset=8,
        titleOrient="left",
        titleAnchor="middle",
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        symbolType="stroke",
        symbolStrokeWidth=3,
        symbolSize=300,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
