""" anyplot.ai
timetable-weekly: Weekly Timetable with Event Blocks
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import math
import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DARK_INK, LIGHT_INK = "#1A1A17", "#FAF8F1"  # text on a block takes the ink that contrasts more with its fill
LINE_HEIGHT = 10  # px per text line inside a block
VIEW_HEIGHT = 330  # approximate px height of the time axis inside the 450 px chart


def relative_luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


# Columns: set these to your table's column names
DAY = "Day"  # role: day
START = "Start"  # role: start
END = "End"  # role: end
TITLE = "Session"  # role: title
CATEGORY = "Program"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("climbing_gym_week.csv")
sessions = [
    ("Monday", "07:00", "10:00", "Reset: Cave wall", "Route setting"),
    ("Monday", "10:00", "11:30", "Boulder intro", "Beginner course"),
    ("Monday", "16:00", "18:00", "Youth squad", "Youth training"),
    ("Monday", "17:00", "19:00", "Belay basics", "Beginner course"),
    ("Monday", "19:30", "21:30", "Boulder social", "Community evening"),
    ("Tuesday", "08:00", "11:00", "New lead lines", "Route setting"),
    ("Tuesday", "12:00", "13:30", "Top-rope 101", "Beginner course"),
    ("Tuesday", "15:00", "16:30", "Juniors", "Youth training"),
    ("Tuesday", "16:30", "18:30", "Comp team", "Youth training"),
    ("Tuesday", "19:00", "21:00", "Crag talk night", "Community evening"),
    ("Wednesday", "09:00", "11:00", "Belay basics", "Beginner course"),
    ("Wednesday", "09:30", "12:00", "Slab refresh", "Route setting"),
    ("Wednesday", "14:00", "15:30", "Kids' wall", "Youth training"),
    ("Wednesday", "16:30", "18:30", "Comp team", "Youth training"),
    ("Wednesday", "20:00", "22:00", "Film night", "Community evening"),
    ("Thursday", "07:00", "10:00", "Reset: Arête", "Route setting"),
    ("Thursday", "10:00", "11:30", "Boulder intro", "Beginner course"),
    ("Thursday", "15:00", "16:30", "Juniors", "Youth training"),
    ("Thursday", "16:00", "18:00", "Youth squad", "Youth training"),
    ("Thursday", "18:30", "20:30", "Footwork clinic", "Beginner course"),
    ("Friday", "07:30", "09:00", "Setters' test", "Route setting"),
    ("Friday", "12:00", "13:30", "Top-rope 101", "Beginner course"),
    ("Friday", "16:30", "18:30", "Comp team", "Youth training"),
    ("Friday", "19:00", "22:00", "Friday jam", "Community evening"),
    ("Saturday", "09:00", "10:30", "Kids' wall", "Youth training"),
    ("Saturday", "10:00", "11:30", "Boulder intro", "Beginner course"),
    ("Saturday", "13:00", "15:00", "Belay basics", "Beginner course"),
    ("Saturday", "17:00", "20:00", "Boulder league", "Community evening"),
    ("Sunday", "10:00", "12:00", "Family climb", "Community evening"),
    ("Sunday", "13:00", "16:00", "Lead course", "Beginner course"),
    ("Sunday", "18:00", "20:00", "Hold wash", "Route setting"),
]
df = pd.DataFrame(sessions, columns=[DAY, START, END, TITLE, CATEGORY])
df[START] = pd.to_timedelta(df[START] + ":00")  # time of day as a duration since midnight
df[END] = pd.to_timedelta(df[END] + ":00")

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
blocks = df.dropna(subset=[DAY, START, END]).copy()
blocks[TITLE] = blocks[TITLE].fillna("").astype(str)
blocks["start_h"] = pd.to_timedelta(blocks[START]) / pd.Timedelta(hours=1)
blocks["end_h"] = pd.to_timedelta(blocks[END]) / pd.Timedelta(hours=1)
blocks = blocks.drop(columns=[START, END])
blocks["start_label"] = [f"{int(h):02d}:{round(h % 1 * 60):02d}" for h in blocks["start_h"]]
blocks["end_label"] = [f"{int(h):02d}:{round(h % 1 * 60):02d}" for h in blocks["end_h"]]

# Columns in calendar order; names outside the weekday list (rooms, stages) keep their data order
seen = list(dict.fromkeys(blocks[DAY].astype(str)))
days = sorted(seen, key=lambda d: (WEEKDAYS.index(d) if d in WEEKDAYS else len(WEEKDAYS), seen.index(d)))
blocks["col"] = blocks[DAY].astype(str).map({d: i for i, d in enumerate(days)})

# Side-by-side lanes: events that overlap share a cluster and split the column; touching events do not overlap
blocks = blocks.sort_values(["col", "start_h", "end_h"])
blocks["lane"], blocks["lanes"] = 0, 1
for _, day_events in blocks.groupby("col", sort=False):
    cluster, lane_ends, cluster_end = [], [], -math.inf
    for idx, row in list(day_events.iterrows()) + [(None, None)]:
        if row is None or row["start_h"] >= cluster_end:
            blocks.loc[cluster, "lanes"] = max(len(lane_ends), 1)
            cluster, lane_ends, cluster_end = [], [], -math.inf
            if row is None:
                break
        lane = next((i for i, e in enumerate(lane_ends) if e <= row["start_h"]), len(lane_ends))
        lane_ends[lane : lane + 1] = [row["end_h"]]
        blocks.loc[idx, "lane"] = lane
        cluster.append(idx)
        cluster_end = max(cluster_end, row["end_h"])

lane_width = 0.92 / blocks["lanes"]
blocks["x0"] = blocks["col"] + 0.04 + blocks["lane"] * lane_width
blocks["x1"] = blocks["x0"] + lane_width
blocks["text_x"] = blocks["x0"] + 0.025

# Text inside a block: narrow side-by-side blocks wrap the title by word and the time range in two lines;
# the time lines start below the title lines and show only where the block is tall enough for all lines
first_hour = math.floor(blocks["start_h"].min())
last_hour = math.ceil(blocks["end_h"].max())
hours_per_line = (last_hour - first_hour) * LINE_HEIGHT / VIEW_HEIGHT
narrow = blocks["lanes"] > 1
blocks["title_lines"] = [t.split() if n else [t] for t, n in zip(blocks[TITLE], narrow, strict=True)]
blocks["time_lines"] = [
    [f"{s}–", str(e)] if n else [f"{s}–{e}"]
    for s, e, n in zip(blocks["start_label"], blocks["end_label"], narrow, strict=True)
]
blocks["n_title_lines"] = blocks["title_lines"].map(len)
blocks["show_time"] = (blocks["n_title_lines"] + blocks["time_lines"].map(len) + 0.4) * hours_per_line <= (
    blocks["end_h"] - blocks["start_h"]
)

categories = list(dict.fromkeys(blocks[CATEGORY].astype(str)))
fills = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(categories)}
blocks["text_color"] = (
    blocks[CATEGORY].astype(str).map(lambda c: LIGHT_INK if relative_luminance(fills[c]) < 0.2 else DARK_INK)
)

hours = list(range(first_hour, last_hour + 1))
day_lookup = "[" + ",".join("'" + d.replace("\\", "\\\\").replace("'", "\\'") + "'" for d in days) + "]"

x_scale = alt.Scale(domain=[0, len(days)], nice=False, zero=False)
y_scale = alt.Scale(domain=[first_hour, last_hour], reverse=True, nice=False, zero=False)
x_axis = alt.Axis(
    orient="top",
    values=[i + 0.5 for i in range(len(days))],
    labelExpr=f"{day_lookup}[floor(datum.value)]",
    labelFontSize=12,
    labelFontWeight="bold",
    labelColor=INK,
    labelPadding=8,
    grid=False,
    ticks=False,
    domain=False,
)
y_axis = alt.Axis(
    values=hours,
    labelExpr="(datum.value < 10 ? '0' : '') + datum.value + ':00'",
    labelOverlap=False,
    grid=True,
    ticks=False,
    domain=False,
)
base = alt.Chart(blocks)

event_blocks = base.mark_rect(cornerRadius=4, stroke=PAGE_BG, strokeWidth=1.5).encode(
    x=alt.X("x0", type="quantitative", scale=x_scale, axis=x_axis, title=None),
    x2="x1",
    y=alt.Y("start_h", type="quantitative", scale=y_scale, axis=y_axis, title="Time of day"),
    y2="end_h",
    color=alt.Color(
        CATEGORY.translate(ESCAPE),
        type="nominal",
        title=CATEGORY,
        sort=categories,
        scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
        legend=alt.Legend(orient="bottom", direction="horizontal", symbolType="square", symbolSize=180),
    ),
    tooltip=[
        alt.Tooltip(TITLE.translate(ESCAPE), title=TITLE),
        alt.Tooltip(DAY.translate(ESCAPE), title=DAY),
        alt.Tooltip("start_label", title=START),
        alt.Tooltip("end_label", title=END),
        alt.Tooltip(CATEGORY.translate(ESCAPE), title=CATEGORY),
    ],
)

day_dividers = (
    alt.Chart(pd.DataFrame({"edge": range(1, len(days))}))
    .mark_rule(color=INK, opacity=0.15, strokeWidth=1)
    .encode(x=alt.X("edge", type="quantitative", scale=x_scale, axis=x_axis, title=None))
)

text_encoding = {
    "x": alt.X("text_x", type="quantitative", scale=x_scale, axis=x_axis, title=None),
    "y": alt.Y("start_h", type="quantitative", scale=y_scale, axis=y_axis, title="Time of day"),
    "color": alt.Color("text_color", type="nominal", scale=None),
}
title_labels = base.mark_text(
    align="left", baseline="top", dy=3, fontSize=9, fontWeight="bold", lineHeight=LINE_HEIGHT
).encode(text=alt.Text("title_lines"), **text_encoding)

# The time range starts below the title, one layer per number of title lines
time_labels = [
    base.transform_filter(f"datum.show_time && datum.n_title_lines == {n}")
    .mark_text(align="left", baseline="top", dy=4 + n * LINE_HEIGHT, fontSize=8, lineHeight=LINE_HEIGHT)
    .encode(text=alt.Text("time_lines"), **text_encoding)
    for n in sorted(blocks["n_title_lines"].unique())
]

title = "Climbing Gym Week · timetable-weekly · python · altair · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))

chart = (
    alt.layer(day_dividers, event_blocks, title_labels, *time_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight=600, anchor="start", offset=8),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.15
    )
    .configure_title(color=INK)
    .configure_legend(
        labelFontSize=10,
        titleFontSize=10,
        labelColor=INK_SOFT,
        titleColor=INK,
        fillColor=PAGE_BG,
        strokeColor=None,
        padding=6,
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
