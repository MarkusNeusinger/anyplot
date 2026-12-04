""" anyplot.ai
stock-event-flags: Stock Chart with Event Flags
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed altair package
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the price line takes position 1, the event types the next positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
EVENT_SHAPES = ["triangle-up", "diamond", "circle", "square", "triangle-down", "cross", "diamond", "circle"]

# Constants
FLAG_SHARE = 0.12  # flag distance from the price, as a share of the price range
CLEAR_DAYS = 21  # a flag clears the price over this many trading days around its date

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CLOSE = "Stock Price ($)"  # role: close
EVENT_DATE = "Event date"  # role: event_date
EVENT_TYPE = "Event Type"  # role: event_type
EVENT_LABEL = "Event"  # role: event_label
FLAG_Y = "Flag position ($)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv"),
# with the event columns filled on the days an event happens and empty elsewhere
np.random.seed(42)
dates = pd.date_range("2024-01-01", periods=180, freq="B")
rets = np.random.normal(0.0005, 0.018, len(dates))
prices = 100 * np.exp(np.cumsum(rets))
events = pd.DataFrame(
    {
        EVENT_DATE: pd.to_datetime(
            [
                "2024-01-25",
                "2024-02-15",
                "2024-03-20",
                "2024-04-24",
                "2024-05-10",
                "2024-06-05",
                "2024-07-24",
                "2024-08-20",
            ]
        ),
        EVENT_TYPE: ["Earnings", "Dividend", "News", "Earnings", "Dividend", "News", "Earnings", "Split"],
        EVENT_LABEL: [
            "Q4 Beat",
            "$0.25 Div",
            "Product Launch",
            "Q1 Results",
            "$0.28 Div",
            "Partnership",
            "Q2 Growth",
            "2:1 Split",
        ],
    }
)
df = pd.DataFrame({DATE: dates, CLOSE: prices}).merge(events, left_on=DATE, right_on=EVENT_DATE, how="left")

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
date_f, close_f, type_f, label_f, flag_f = (c.translate(ESCAPE) for c in (DATE, CLOSE, EVENT_TYPE, EVENT_LABEL, FLAG_Y))

# Flags alternate above and below the price, measured from the local high or low
price_range = df[CLOSE].max() - df[CLOSE].min()
offset = price_range * FLAG_SHARE
local_high = df[CLOSE].rolling(CLEAR_DAYS, center=True, min_periods=1).max()
local_low = df[CLOSE].rolling(CLEAR_DAYS, center=True, min_periods=1).min()
ev = df.loc[df[EVENT_TYPE].notna()].copy()
is_above = np.arange(len(ev)) % 2 == 0
ev[FLAG_Y] = np.where(is_above, local_high[ev.index] + offset, local_low[ev.index] - offset)
ev_above, ev_below = ev[is_above], ev[~is_above]
flag_end = ev.copy()
flag_end[CLOSE] = flag_end[FLAG_Y]
conn = pd.concat([ev, flag_end])

# The y range ends a label's height beyond the outermost flags and the price
y_domain = [
    min(df[CLOSE].min(), ev[FLAG_Y].min()) - offset * 0.9,
    max(df[CLOSE].max(), ev[FLAG_Y].max()) + offset * 0.9,
]
y_scale = alt.Scale(domain=y_domain, nice=False)

types = list(ev[EVENT_TYPE].unique())
color_scale = alt.Scale(domain=types, range=IMPRINT_PALETTE[1:])
shape_scale = alt.Scale(domain=types, range=EVENT_SHAPES)

price_line = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(date_f, type="temporal", title=DATE, axis=alt.Axis(format="%b %Y", tickCount="month", grid=False)),
        y=alt.Y(close_f, type="quantitative", title=CLOSE, scale=y_scale),
        tooltip=[
            alt.Tooltip(date_f, type="temporal", title=DATE),
            alt.Tooltip(close_f, type="quantitative", title=CLOSE, format="$.2f"),
        ],
    )
)

connector_lines = (
    alt.Chart(conn)
    .mark_line(strokeDash=[4, 4], strokeWidth=1.5, opacity=0.6, color=INK_SOFT)
    .encode(
        x=alt.X(date_f, type="temporal"),
        y=alt.Y(close_f, type="quantitative", scale=y_scale),
        detail=alt.Detail(date_f, type="temporal"),
    )
)

flags = (
    alt.Chart(ev)
    .mark_point(size=320, filled=True, opacity=1, strokeWidth=2, stroke=PAGE_BG)
    .encode(
        x=alt.X(date_f, type="temporal"),
        y=alt.Y(flag_f, type="quantitative", scale=y_scale),
        color=alt.Color(type_f, type="nominal", scale=color_scale, legend=alt.Legend(title=EVENT_TYPE)),
        shape=alt.Shape(type_f, type="nominal", scale=shape_scale, legend=None),
        tooltip=[
            alt.Tooltip(date_f, type="temporal", title=EVENT_DATE),
            alt.Tooltip(type_f, type="nominal", title=EVENT_TYPE),
            alt.Tooltip(label_f, type="nominal", title=EVENT_LABEL),
            alt.Tooltip(close_f, type="quantitative", title=CLOSE, format="$.2f"),
        ],
    )
)

labels_above = (
    alt.Chart(ev_above)
    .mark_text(fontSize=11, fontWeight="bold", color=INK, dy=-18)
    .encode(
        x=alt.X(date_f, type="temporal"),
        y=alt.Y(flag_f, type="quantitative", scale=y_scale),
        text=alt.Text(label_f, type="nominal"),
    )
)
labels_below = (
    alt.Chart(ev_below)
    .mark_text(fontSize=11, fontWeight="bold", color=INK, dy=18)
    .encode(
        x=alt.X(date_f, type="temporal"),
        y=alt.Y(flag_f, type="quantitative", scale=y_scale),
        text=alt.Text(label_f, type="nominal"),
    )
)

title_str = "Tech Stock 2024 · stock-event-flags · python · altair · anyplot.ai"

chart = (
    alt.layer(price_line, connector_lines, flags, labels_above, labels_below)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=16, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelFontSize=10,
        titleFontSize=10,
        labelColor=INK_SOFT,
        titleColor=INK,
        symbolSize=150,
        padding=10,
        titlePadding=8,
    )
    .interactive()
)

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
