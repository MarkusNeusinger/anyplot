"""anyplot.ai
timeline-basic: Event Timeline
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
CATEGORY = "Kind"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("milestones.csv")
# An invented novel, from its first draft to its film
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2015-03-12",
                "2015-09-24",
                "2016-02-08",
                "2016-06-17",
                "2016-11-03",
                "2017-05-19",
                "2017-11-14",
                "2021-02-26",
                "2021-08-12",
                "2022-03-07",
                "2022-10-21",
                "2023-03-30",
            ]
        ),
        EVENT: [
            "First Draft Finished",
            "Second Draft Finished",
            "Final Manuscript Sent",
            "Literary Agent Signed",
            "Book Deal Signed",
            "Novel Published",
            "Paperback Released",
            "Film Rights Sold",
            "Screenplay Finished",
            "Filming Begins",
            "Film Premiere",
            "Streaming Release",
        ],
        CATEGORY: [
            "Writing",
            "Writing",
            "Writing",
            "Publishing",
            "Publishing",
            "Publishing",
            "Publishing",
            "Film",
            "Writing",
            "Film",
            "Film",
            "Film",
        ],
    }
)

# Plot: reads only df and the constants above
# Within a cluster of close events, labels alternate above and below the axis and step down toward
# the axis, so a later stem never crosses an earlier label; the height is layout, only the date is data
cluster = (df[DATE].diff() > pd.Timedelta(days=365)).cumsum()
pos = df.groupby(cluster).cumcount()
size = df.groupby(cluster)[DATE].transform("size")
side = pos.mod(2).map({0: 1, 1: -1})
level = (size + 1 - pos.mod(2)) // 2 - pos // 2
marker_y = side * level
events = pd.DataFrame(
    {
        "date": df[DATE],
        "event": df[EVENT],
        "when": df[DATE].map(lambda d: f"{d.day} {d:%b %Y}"),
        "category": df[CATEGORY],
        "marker_y": marker_y,
        # above the axis: name over date over marker; below: marker, name, date
        "name_y": marker_y + side.map({1: 0.72, -1: -0.36}),
        "when_y": marker_y + side.map({1: 0.36, -1: -0.72}),
        "axis_y": 0,
    }
)

categories = list(dict.fromkeys(df[CATEGORY].dropna().astype(str)))
color = alt.Color(
    "category:N",
    title=CATEGORY,
    sort=None,
    scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
    legend=alt.Legend(orient="top", direction="horizontal", labelFontSize=11, titleFontSize=12, symbolSize=180),
)
reach = level.max() + 1.0
y_scale = alt.Scale(domain=[-reach, reach])
x_start = pd.Timestamp(year=df[DATE].min().year, month=1, day=1)
x_scale = alt.Scale(domain=[x_start.isoformat(), (df[DATE].max() + pd.Timedelta(days=430)).isoformat()])

axis_line = alt.Chart(events).mark_rule(color=INK_SOFT, strokeWidth=2).encode(y=alt.Y("axis_y:Q", scale=y_scale))

connectors = (
    alt.Chart(events)
    .mark_rule(strokeWidth=1.6, opacity=1)
    .encode(x=alt.X("date:T", scale=x_scale), y=alt.Y("axis_y:Q", scale=y_scale), y2="marker_y:Q", color=color)
)

points = (
    alt.Chart(events)
    .mark_circle(size=130, stroke=PAGE_BG, strokeWidth=1.5, opacity=1)
    .encode(
        x=alt.X(
            "date:T",
            scale=x_scale,
            title="Year",
            axis=alt.Axis(format="%Y", tickCount="year", labelAngle=0, grid=False, labelColor=INK_SOFT, titleColor=INK),
        ),
        y=alt.Y("marker_y:Q", scale=y_scale),
        color=color,
        tooltip=[
            alt.Tooltip("date:T", title=DATE, format="%B %d, %Y"),
            alt.Tooltip("event:N", title=EVENT),
            alt.Tooltip("category:N", title=CATEGORY),
        ],
    )
)

names = (
    alt.Chart(events)
    .mark_text(align="left", baseline="middle", dx=-6, fontSize=11, fontWeight="bold", color=INK)
    .encode(x=alt.X("date:T", scale=x_scale), y=alt.Y("name_y:Q", scale=y_scale), text="event:N")
)

whens = (
    alt.Chart(events)
    .mark_text(align="left", baseline="middle", dx=-6, fontSize=10, color=INK_SOFT)
    .encode(x=alt.X("date:T", scale=x_scale), y=alt.Y("when_y:Q", scale=y_scale), text="when:N")
)

title = "From First Draft to Film · timeline-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(axis_line, connectors, points, names, whens)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1, 67 / len(title))), anchor="middle", color=INK),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelFontSize=11, titleFontSize=12)
    .configure_axisY(disable=True)
    .configure_legend(labelColor=INK_SOFT, titleColor=INK)
    .interactive()
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) to the canonical landscape canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
w, h = img.size
if w > TW or h > TH:
    raise SystemExit(f"altair vl-convert produced {w}x{h}, exceeds target {TW}x{TH}")
if (w, h) != (TW, TH):
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - w) // 2, (TH - h) // 2))
    canvas.save(f"plot-{THEME}.png")
