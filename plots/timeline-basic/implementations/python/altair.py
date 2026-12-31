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
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2016-03-04",
                "2016-09-18",
                "2017-02-11",
                "2017-03-26",
                "2017-09-14",
                "2018-04-12",
                "2021-07-08",
                "2021-09-02",
                "2022-03-21",
                "2022-10-05",
                "2023-02-17",
                "2023-11-03",
            ]
        ),
        EVENT: [
            "First Draft Started",
            "First Draft Finished",
            "Final Draft Finished",
            "Agent Signed",
            "Book Deal Signed",
            "Novel Published",
            "Film Rights Sold",
            "Screenwriter Hired",
            "Script Finished",
            "Filming Started",
            "Filming Wrapped",
            "Film Premiere",
        ],
        CATEGORY: [
            "Writing",
            "Writing",
            "Writing",
            "Publishing",
            "Publishing",
            "Publishing",
            "Film",
            "Film",
            "Film",
            "Film",
            "Film",
            "Film",
        ],
    }
)

# Plot: reads only df and the constants above
# Labels alternate above and below the axis; the offset is layout, only the date is data
side = pd.Series([1 if i % 2 == 0 else -1 for i in range(len(df))], index=df.index)
# two heights per side; the lower side starts on the far tier so a long connector never crosses a name
tier = pd.Series([((i // 2) + (i % 2)) % 2 for i in range(len(df))], index=df.index)
events = pd.DataFrame(
    {
        "date": df[DATE],
        "event": df[EVENT],
        "category": df[CATEGORY],
        "side": side,
        "marker_y": side * (1.1 + 1.6 * tier),
        "axis_y": 0,
    }
)
# Name on the first line, full date on the second, right beside its own marker
events["label"] = [[name, day.strftime("%d %b %Y")] for name, day in zip(df[EVENT], df[DATE], strict=True)]

categories = list(dict.fromkeys(df[CATEGORY].dropna().astype(str)))
color = alt.Color(
    "category:N",
    title=CATEGORY,
    sort=None,
    scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
    legend=alt.Legend(orient="top", direction="horizontal", labelFontSize=11, titleFontSize=12, symbolSize=180),
)
y_scale = alt.Scale(domain=[-4.6, 4.6])
x_scale = alt.Scale(
    domain=[
        (df[DATE].min() - pd.Timedelta(days=300)).isoformat(),
        (df[DATE].max() + pd.Timedelta(days=300)).isoformat(),
    ]
)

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
            title=DATE,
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


def label_layer(subset, baseline, dy):
    return (
        alt.Chart(subset)
        .mark_text(align="center", baseline=baseline, dy=dy, fontSize=10, fontWeight="bold", color=INK, lineHeight=12)
        .encode(x=alt.X("date:T", scale=x_scale), y=alt.Y("marker_y:Q", scale=y_scale), text="label:N")
    )


labels = alt.layer(
    label_layer(events[events["side"] > 0], "bottom", -16), label_layer(events[events["side"] < 0], "top", 12)
)

chart = (
    alt.layer(axis_line, connectors, points, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "From First Draft to Film · timeline-basic · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelFontSize=10, titleFontSize=12)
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
