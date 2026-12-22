""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import math
import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Legend, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
COLUMN_FILL = 0.92  # share of a day column the blocks use, leaving a gutter between days
MIN_HOURS_FOR_TIME = 0.9  # blocks shorter than this carry their title alone
DARK_TEXT = "#1A1A17"
LIGHT_TEXT = "#FAF8F1"


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB colour."""
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Class"  # role: title
CATEGORY = "Programme"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
classes = [
    ("Monday", "06:30", "07:30", "Sunrise spin", "Fitness"),
    ("Monday", "08:00", "09:00", "Vinyasa yoga", "Mind & Body"),
    ("Monday", "09:00", "10:00", "Aqua fit", "Aquatics"),
    ("Monday", "10:00", "11:30", "Tennis clinic", "Racket sports"),
    ("Monday", "16:00", "17:00", "Junior swim", "Kids"),
    ("Monday", "16:30", "17:30", "Squash ladder", "Racket sports"),
    ("Monday", "18:30", "19:30", "HIIT circuit", "Fitness"),
    ("Monday", "19:30", "20:30", "Pilates mat", "Mind & Body"),
    ("Tuesday", "07:00", "08:00", "Lap swim", "Aquatics"),
    ("Tuesday", "15:30", "16:30", "Kids climb", "Kids"),
    ("Tuesday", "18:00", "19:30", "Badminton", "Racket sports"),
    ("Tuesday", "18:30", "19:30", "Spin 45", "Fitness"),
    ("Tuesday", "19:30", "20:30", "Breathwork", "Mind & Body"),
    ("Wednesday", "06:30", "07:15", "Early lanes", "Aquatics"),
    ("Wednesday", "09:30", "10:30", "Yin yoga", "Mind & Body"),
    ("Wednesday", "11:00", "12:00", "Strength 101", "Fitness"),
    ("Wednesday", "17:00", "18:00", "Mini tennis", "Kids"),
    ("Wednesday", "19:00", "21:00", "Club doubles", "Racket sports"),
    ("Thursday", "07:00", "08:00", "Sunrise spin", "Fitness"),
    ("Thursday", "08:00", "08:45", "Stretch", "Mind & Body"),
    ("Thursday", "12:00", "13:00", "Aqua fit", "Aquatics"),
    ("Thursday", "16:00", "17:00", "Kids gym", "Kids"),
    ("Thursday", "16:00", "17:30", "Swim squad", "Aquatics"),
    ("Thursday", "18:30", "19:30", "Boxfit", "Fitness"),
    ("Friday", "07:00", "08:00", "Lap swim", "Aquatics"),
    ("Friday", "10:00", "11:00", "Pilates mat", "Mind & Body"),
    ("Friday", "17:30", "19:00", "Squash open", "Racket sports"),
    ("Friday", "18:00", "19:00", "HIIT circuit", "Fitness"),
    ("Friday", "19:30", "21:30", "Night swim", "Aquatics"),
    ("Saturday", "08:00", "09:30", "Running club", "Fitness"),
    ("Saturday", "09:00", "10:00", "Toddler splash", "Kids"),
    ("Saturday", "10:30", "12:00", "Tennis social", "Racket sports"),
    ("Saturday", "14:00", "15:30", "Kids camp", "Kids"),
    ("Saturday", "17:00", "18:00", "Sound bath", "Mind & Body"),
]
df = pd.DataFrame(classes, columns=[DAY, START, END, TITLE, CATEGORY])
df[START] = pd.to_timedelta(df[START] + ":00")  # time of day as a duration since midnight
df[END] = pd.to_timedelta(df[END] + ":00")

# Plot: reads only df and the constants above
events = pd.DataFrame(
    {
        DAY: df[DAY].astype("string").fillna(""),
        TITLE: df[TITLE].astype("string").fillna(""),
        CATEGORY: df[CATEGORY].astype("string").fillna("Other"),
        "top": pd.to_timedelta(df[START], errors="coerce").dt.total_seconds() / 3600,
        "bottom": pd.to_timedelta(df[END], errors="coerce").dt.total_seconds() / 3600,
    }
).dropna(subset=["top", "bottom"])
events[START] = [f"{int(h):02d}:{round(h % 1 * 60):02d}" for h in events["top"]]
events[END] = [f"{int(h):02d}:{round(h % 1 * 60):02d}" for h in events["bottom"]]

# Days in calendar order; names outside the weekday list follow in data order
days = sorted(events[DAY].unique(), key=lambda d: WEEKDAYS.index(d) if d in WEEKDAYS else len(WEEKDAYS))
events["column"] = events[DAY].map({d: i for i, d in enumerate(days)})

# Overlapping events in a day share its column side by side; touching events keep the full width
events = events.sort_values(["column", "top", "bottom"], kind="stable")
lane_of, lanes_of = {}, {}
for _, day_events in events.groupby("column", sort=False):
    cluster, cluster_end, lane_ends = [], -math.inf, []
    for idx, row in list(day_events.iterrows()) + [(None, None)]:
        if row is None or row["top"] >= cluster_end:
            lanes_of.update({member: len(lane_ends) for member in cluster})
            if row is None:
                break
            cluster, cluster_end, lane_ends = [], -math.inf, []
        lane = next((k for k, lane_end in enumerate(lane_ends) if lane_end <= row["top"]), len(lane_ends))
        lane_ends[lane : lane + 1] = [row["bottom"]]
        lane_of[idx] = lane
        cluster.append(idx)
        cluster_end = max(cluster_end, row["bottom"])

events["lane"] = pd.Series(lane_of)
events["lanes"] = pd.Series(lanes_of)
lane_width = COLUMN_FILL / events["lanes"]
events["left"] = events["column"] + (1 - COLUMN_FILL) / 2 + events["lane"] * lane_width
events["right"] = events["left"] + lane_width
events["time_range"] = events[START].astype(str) + "–" + events[END].astype(str)
events["time_label"] = events["time_range"].where(events["bottom"] - events["top"] >= MIN_HOURS_FOR_TIME, "")

categories = list(events[CATEGORY].unique())
colors = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(categories)}
events["fill"] = events[CATEGORY].map(colors)
events["text_color"] = [
    DARK_TEXT
    if (luminance(c) + 0.05) / (luminance(DARK_TEXT) + 0.05) >= (luminance(LIGHT_TEXT) + 0.05) / (luminance(c) + 0.05)
    else LIGHT_TEXT
    for c in events["fill"]
]
events["text_x"] = events["left"] + 0.018

first_hour = math.floor(events["top"].min())
last_hour = math.ceil(events["bottom"].max())
hours = list(range(first_hour, last_hour + 1))

title = "Riverside Sports Centre · timetable-weekly · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(0, len(days)),
    y_range=Range1d(last_hour, first_hour),  # earliest hour at the top
    x_axis_location="above",
    y_axis_label="Time of day",
    toolbar_location=None,
    min_border_bottom=40,
    min_border_left=200,
    min_border_top=60,
    min_border_right=60,
)

renderers = []
for category in categories:
    source = ColumnDataSource(events[events[CATEGORY] == category])
    blocks = p.quad(
        left="left",
        right="right",
        top="top",
        bottom="bottom",
        source=source,
        fill_color="fill",
        line_color=PAGE_BG,
        line_width=4,
    )
    renderers.append((category, [blocks]))
    p.text(
        x="text_x",
        y="top",
        text=TITLE,
        source=source,
        text_color="text_color",
        text_font_size="22pt",
        text_font_style="bold",
        text_baseline="top",
        y_offset=12,
    )
    p.text(
        x="text_x",
        y="top",
        text="time_label",
        source=source,
        text_color="text_color",
        text_font_size="19pt",
        text_baseline="top",
        y_offset=50,
    )

p.add_tools(
    HoverTool(
        renderers=[r for _, group in renderers for r in group],
        tooltips=[
            (TITLE, f"@{{{TITLE}}}"),
            (DAY, f"@{{{DAY}}}"),
            ("Time", "@time_range"),
            (CATEGORY, f"@{{{CATEGORY}}}"),
        ],
    )
)

legend = Legend(items=renderers, orientation="horizontal", location="center", title=CATEGORY)
p.add_layout(legend, "below")

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = title_size
p.title.text_font_style = "bold"

p.xaxis.ticker = FixedTicker(ticks=[i + 0.5 for i in range(len(days))])
p.xaxis.major_label_overrides = {i + 0.5: day for i, day in enumerate(days)}
p.xaxis.major_label_text_font_size = "36pt"
p.xaxis.major_label_text_font_style = "bold"
p.xaxis.major_label_text_color = INK
p.xaxis.axis_line_color = None
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None

p.yaxis.ticker = FixedTicker(ticks=hours)
p.yaxis.major_label_overrides = {h: f"{h:02d}:00" for h in hours}
p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_font_style = "normal"
p.yaxis.major_label_text_font_size = "30pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_width = 2
p.xgrid.ticker = FixedTicker(ticks=list(range(1, len(days))))
p.xgrid.grid_line_color = INK_MUTED
p.xgrid.grid_line_alpha = 0.35
p.xgrid.grid_line_width = 2

p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 48
p.legend.padding = 20
p.legend.margin = 20
p.legend.background_fill_color = PAGE_BG
p.legend.border_line_color = None
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save: interactive HTML, then a headless Chrome screenshot of it as the PNG
output_file(f"plot-{THEME}.html", title="timetable-weekly · bokeh")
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
