""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-22
"""

import os
import textwrap

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
GAP = 0.03  # share of a day column left empty on each side of its blocks
LABEL_FONT = 34  # text inside the blocks and the day headers, in source pixels

# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
EVENT = "Event"  # role: title
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("timetable.csv")
rows = [
    ("Monday", "06:30", "07:30", "Spin class", "Fitness"),
    ("Monday", "09:00", "10:00", "Aqua fit", "Aquatics"),
    ("Monday", "16:00", "17:00", "Swim school", "Kids"),
    ("Monday", "16:30", "17:30", "Junior judo", "Martial arts"),
    ("Monday", "18:00", "19:30", "Karate", "Martial arts"),
    ("Monday", "19:30", "20:30", "HIIT circuit", "Fitness"),
    ("Tuesday", "07:00", "08:00", "Lane swim", "Aquatics"),
    ("Tuesday", "10:00", "11:00", "Pilates", "Fitness"),
    ("Tuesday", "15:30", "16:30", "Mini gym", "Kids"),
    ("Tuesday", "18:00", "19:00", "Boxing", "Martial arts"),
    ("Tuesday", "18:30", "20:00", "Masters swim", "Aquatics"),
    ("Wednesday", "06:30", "07:30", "Spin class", "Fitness"),
    ("Wednesday", "12:00", "12:45", "Lunch core", "Fitness"),
    ("Wednesday", "16:00", "17:00", "Swim school", "Kids"),
    ("Wednesday", "19:00", "20:30", "Kickboxing", "Martial arts"),
    ("Thursday", "07:00", "08:00", "Lane swim", "Aquatics"),
    ("Thursday", "09:30", "10:30", "Yoga flow", "Fitness"),
    ("Thursday", "10:00", "11:00", "Aqua fit", "Aquatics"),
    ("Thursday", "15:30", "16:30", "Mini gym", "Kids"),
    ("Thursday", "18:00", "19:30", "Karate", "Martial arts"),
    ("Friday", "06:30", "07:30", "Spin class", "Fitness"),
    ("Friday", "16:00", "17:30", "Kids splash", "Kids"),
    ("Friday", "17:30", "18:30", "Water polo", "Aquatics"),
    ("Friday", "19:00", "20:00", "Zumba", "Fitness"),
    ("Saturday", "08:00", "09:30", "Bootcamp", "Fitness"),
    ("Saturday", "09:00", "10:30", "Junior judo", "Martial arts"),
    ("Saturday", "10:00", "11:30", "Family swim", "Kids"),
    ("Saturday", "13:00", "15:00", "Open water", "Aquatics"),
    ("Sunday", "09:00", "10:30", "Yoga flow", "Fitness"),
    ("Sunday", "11:00", "13:00", "Family swim", "Kids"),
    ("Sunday", "17:00", "18:00", "Tai chi", "Martial arts"),
]
df = pd.DataFrame(rows, columns=[DAY, START, END, EVENT, CATEGORY])
df[START] = pd.to_datetime(df[START], format="%H:%M")
df[END] = pd.to_datetime(df[END], format="%H:%M")

# Plot: reads only df and the constants above; times may be datetimes or "HH:MM" text
starts = pd.to_datetime(df[START], format="mixed", errors="coerce")
ends = pd.to_datetime(df[END], format="mixed", errors="coerce")
events = df.assign(
    _t0=starts.dt.hour + starts.dt.minute / 60,
    _t1=ends.dt.hour + ends.dt.minute / 60,
    _span=starts.dt.strftime("%H:%M") + "–" + ends.dt.strftime("%H:%M"),
)
events = events[events["_t1"] > events["_t0"]].dropna(subset=[DAY, CATEGORY])
present = set(events[DAY].astype(str))
days = [d for d in WEEKDAYS if d in present] + [d for d in dict.fromkeys(events[DAY].astype(str)) if d not in WEEKDAYS]
day_index = {d: i for i, d in enumerate(days)}
categories = list(dict.fromkeys(events[CATEGORY].astype(str)))

# Side-by-side lanes: events whose times strictly overlap share their day column
events = events.assign(_col=events[DAY].astype(str).map(day_index)).sort_values(["_col", "_t0", "_t1"])
events["_lane"] = 0
events["_lanes"] = 1
for _, day_events in events.groupby("_col", sort=False):
    cluster, lane_ends, cluster_end = [], [], -1.0
    for idx, ev in day_events.iterrows():
        if ev["_t0"] >= cluster_end and cluster:
            events.loc[cluster, "_lanes"] = len(lane_ends)
            cluster, lane_ends = [], []
        free = next((k for k, t in enumerate(lane_ends) if t <= ev["_t0"]), len(lane_ends))
        if free == len(lane_ends):
            lane_ends.append(ev["_t1"])
        else:
            lane_ends[free] = ev["_t1"]
        events.loc[idx, "_lane"] = free
        cluster.append(idx)
        cluster_end = ev["_t1"] if len(cluster) == 1 else max(cluster_end, ev["_t1"])
    events.loc[cluster, "_lanes"] = len(lane_ends)

first_hour = int(events["_t0"].min())
last_hour = int(-(-events["_t1"].max() // 1))
header_px = LABEL_FONT * 2.2  # band above the first hour that holds the day names
px_per_hour = (1800 - 330 - header_px) / (last_hour - first_hour)  # plot area height between title and legend
header_top = first_hour - header_px / px_per_hour
px_per_day = (3200 - 360) / len(days)  # plot area width beside the time axis
line_step = LABEL_FONT * 1.05 / px_per_hour  # one text line, in hours

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=LABEL_FONT,
    value_label_font_size=LABEL_FONT,
    value_colors=(INK,) * len(IMPRINT_PALETTE),
    opacity="0.38",
    opacity_hover="0.5",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width=3,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="timetable-weekly · python · pygal · anyplot.ai",
    y_title="Time of day",
    inverse_y_axis=True,
    range=(header_top, last_hour),
    xrange=(0, len(days)),
    show_x_labels=False,
    y_labels=[{"label": f"{h:02d}:00", "value": h} for h in range(first_hour, last_hour + 1)],
    show_x_guides=False,
    show_y_guides=True,
    fill=True,
    allow_interruptions=True,
    dots_size=0,
    print_labels=True,
    print_values=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(categories),
    legend_box_size=36,
    truncate_legend=-1,
    truncate_label=-1,
    margin=40,
    spacing=30,
)

# One series per category; each block is a closed outline, blocks split by None so pygal fills each one
for cat in categories:
    outline = [(0, None)]
    for _, ev in events[events[CATEGORY].astype(str) == cat].iterrows():
        width = (1 - 2 * GAP) / ev["_lanes"]
        x0 = ev["_col"] + GAP + ev["_lane"] * width
        x1 = x0 + width - 0.012
        t0, t1 = ev["_t0"], ev["_t1"]
        # Text lines that fit the block: the title wrapped to its width, then the time range.
        # pygal sets a label one font size right of and below its point; a monospace glyph is 0.6 font sizes wide.
        fit_chars = max(4, int(((x1 - x0) * px_per_day - LABEL_FONT * 1.25) / (LABEL_FONT * 0.6)))
        fit_lines = max(1, int(((t1 - t0) * px_per_hour - LABEL_FONT * 1.58) / (LABEL_FONT * 1.05)) + 1)
        span = ev["_span"]
        # A word longer than the lane is split into even hyphenated pieces instead of running past the block edge
        title = " ".join(
            "- ".join(textwrap.wrap(w, -(-len(w) // -(-len(w) // (fit_chars - 1))))) if len(w) > fit_chars else w
            for w in str(ev[EVENT]).split()
        )
        lines = textwrap.wrap(title, fit_chars, break_long_words=False)
        span_lines = [span] if len(span) <= fit_chars else span.replace("–", "– ").split(" ")
        if len(lines) + len(span_lines) <= fit_lines:  # the time range shows whole or not at all
            lines += span_lines
        outline += [
            {"value": (x0, t0), "label": lines[0]},
            {"value": (x1, t0)},
            {"value": (x1, t1)},
            {"value": (x0, t1)},
            *[{"value": (x0, t0 + k * line_step), "label": line} for k, line in enumerate(lines[1:fit_lines], 1)],
            {"value": (x0, t0)},
            (x0, None),
        ]
    chart.add(cat, outline, show_dots=True)

# Day headers: one labelled point per column in the band above the first hour; a title-less series has no legend entry
# (pygal starts a point's label one font size right of it, so the point sits left of the column centre by half the name)
headers = [
    {"value": (i + 0.5 - (len(d) * LABEL_FONT * 0.3 + LABEL_FONT) / px_per_day, header_top), "label": d}
    for i, d in enumerate(days)
]
chart.add(None, headers, stroke=False, fill=False, show_dots=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
