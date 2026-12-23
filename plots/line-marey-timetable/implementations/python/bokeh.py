"""anyplot.ai
line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, FixedTicker, HoverTool, Legend, LinearAxis, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per direction in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRIP = "Trip"  # role: trip_id
STATION = "Station"  # role: station
DISTANCE = "Distance along line (km)"  # role: distance_km
TIME = "Time of day"  # role: time
DIRECTION = "Direction"  # role: direction

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
# A two-track commuter line from the city to a technology campus and harbour.
stations = [
    ("Central Terminal", 0.0),
    ("Exchange Street", 3.2),
    ("University", 7.5),
    ("Campus North", 10.4),
    ("Science Park", 15.9),
    ("Foundry Lane", 19.0),
    ("Datacenter Junction", 25.6),
    ("Fiber Works", 29.1),
    ("Ridgeway", 34.8),
    ("Silicon Bay", 38.0),
    ("Port Ashby", 43.6),
]
express_stops = {0, 2, 4, 6, 9, 10}
service_day = pd.Timestamp("2026-03-02")
# Minutes an overtaken train arrives before and leaves after the express: two as drawn, one more for rounding
headway = 3


def run_trip(order, stops, speed_kmh, start, dwell):
    """Arrival and departure minutes at every station of the order, stopping only at stops."""
    rows, t = [], float(start)
    for j, k in enumerate(order):
        if j:
            t += abs(stations[k][1] - stations[order[j - 1]][1]) / speed_kmh * 60 + (1 if k in stops else 0)
        wait = dwell if (k in stops and 0 < j < len(order) - 1) else 0
        rows.append([k, t, t + wait, k in stops])
        t += wait
    return rows


trips = []
for direction, order, offset, first_id in [
    ("Southbound", list(range(len(stations))), 0, 101),
    ("Northbound", list(range(len(stations)))[::-1], 8, 102),
]:
    stoppers = [run_trip(order, set(order), 52, 360 + offset + 30 * i, 1) for i in range(7)]
    expresses = [run_trip(order, express_stops, 92, 372 + offset + 30 * i, 1) for i in range(6)]
    # Same-direction trains overtake only at a station: the stopper waits there for the express
    changed = True
    while changed:
        changed = False
        for s in stoppers:
            for e in expresses:
                for j in range(len(order) - 1):
                    if s[j][1] <= e[j][1] and e[j + 1][1] < s[j + 1][1]:
                        # Arriving in time, the stopper waits here until the express is gone; arriving too
                        # late, the whole trip moves behind the express and the meeting is checked upstream
                        in_time = s[j][1] <= e[j][1] - headway
                        delay = e[j][2] + headway - (s[j][2] if in_time else s[j][1])
                        if delay > 0:
                            for k, later in enumerate(s[j:]):
                                later[1] += delay if (k or not in_time) else 0
                                later[2] += delay
                            changed = True
    for n, legs in enumerate(stoppers + expresses):
        trip_id = f"T{first_id + 2 * n}"
        for k, arr, dep, stopped in legs:
            if not stopped:
                continue
            for minute in sorted({round(arr), round(dep)}):
                clock = service_day + pd.Timedelta(minutes=minute)
                trips.append((trip_id, stations[k][0], stations[k][1], clock, direction))

df = pd.DataFrame(trips, columns=[TRIP, STATION, DISTANCE, TIME, DIRECTION])

# Plot: reads only df and the constants above
times = pd.to_datetime(df[TIME], errors="coerce")
ms = (times - pd.Timestamp("1970-01-01")) / pd.Timedelta(milliseconds=1)
lines = df.assign(epoch_ms=ms).sort_values([TRIP, "epoch_ms"], kind="stable")

station_km = df.dropna(subset=[DISTANCE]).groupby(STATION, sort=False)[DISTANCE].first()
station_ticks = sorted(float(v) for v in station_km.unique())
km_low, km_high = min(station_ticks), max(station_ticks)
km_pad = 0.035 * (km_high - km_low or 1.0)

hours = pd.date_range(times.min().floor("h"), times.max().ceil("h"), freq="h")
hour_ms = [float((h - pd.Timestamp("1970-01-01")) / pd.Timedelta(milliseconds=1)) for h in hours]
ms_pad = 0.012 * (ms.max() - ms.min() or 3.6e6)

title = "Campus Line Weekday Morning · line-marey-timetable · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_type="datetime",
    x_axis_label=TIME,
    y_axis_label=STATION,
    x_range=Range1d(ms.min() - ms_pad, ms.max() + ms_pad),
    y_range=Range1d(km_high + km_pad, km_low - km_pad),
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=200,
    min_border_top=120,
    min_border_right=90,
)

legend_items = []
for i, direction in enumerate(lines[DIRECTION].dropna().unique()):
    trips_dir = lines[lines[DIRECTION] == direction].groupby(TRIP, sort=False)
    source = ColumnDataSource(
        {
            "xs": [g["epoch_ms"].tolist() for _, g in trips_dir],
            "ys": [g[DISTANCE].tolist() for _, g in trips_dir],
            "trip": [str(name) for name, _ in trips_dir],
            "direction": [str(direction)] * trips_dir.ngroups,
        }
    )
    renderer = p.multi_line(
        xs="xs",
        ys="ys",
        source=source,
        line_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_width=4,
        line_alpha=0.9,
        line_cap="round",
    )
    legend_items.append((str(direction), [renderer]))

p.add_tools(HoverTool(tooltips=[(TRIP, "@trip"), (DIRECTION, "@direction")], line_policy="nearest"))

# Station axis: names on the left at their real distance, kilometres on the right
p.yaxis.ticker = FixedTicker(ticks=station_ticks)
p.yaxis.major_label_overrides = {float(km): str(name) for name, km in station_km.items()}
p.ygrid.ticker = FixedTicker(ticks=station_ticks)
km_axis = LinearAxis(axis_label=DISTANCE, ticker=FixedTicker(ticks=station_ticks))
p.add_layout(km_axis, "right")

# Time axis: a tick and a grid line at every hour
p.xaxis.ticker = FixedTicker(ticks=hour_ms)
p.xgrid.ticker = FixedTicker(ticks=hour_ms)
p.xaxis.formatter = DatetimeTickFormatter(hours="%H:%M", minutes="%H:%M", days="%H:%M", hourmin="%H:%M")

legend = Legend(items=legend_items, title=DIRECTION, orientation="horizontal", location="top_left")
p.add_layout(legend, "above")

# Style
title_size = round(50 * min(1.0, 67 / len(title)))
p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "left"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

for axis in p.xaxis + p.yaxis:
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = None
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
    axis.axis_label_standoff = 30

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15
p.xgrid.level = "underlay"
p.ygrid.level = "underlay"

p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 70
p.legend.label_standoff = 16
p.legend.spacing = 40
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save: interactive HTML, then a headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title="line-marey-timetable · bokeh")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
