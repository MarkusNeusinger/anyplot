"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Time"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming Hours (millions)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streams.csv")
np.random.seed(42)
months = pd.date_range(start="2022-01-01", periods=24, freq="MS")
genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical"]

# Each genre gets its own trend direction, seasonal phase, and amplitude so bands
# diverge rather than swelling and shrinking in lockstep
base_by_genre = {"Pop": 150, "Rock": 100, "Hip-Hop": 120, "Electronic": 80, "Jazz": 40, "Classical": 30}
trend_by_genre = {"Pop": 25, "Rock": -20, "Hip-Hop": 35, "Electronic": 15, "Jazz": -5, "Classical": 5}
phase_by_genre = {
    "Pop": 0,
    "Rock": np.pi / 3,
    "Hip-Hop": np.pi / 2,
    "Electronic": np.pi,
    "Jazz": np.pi / 4,
    "Classical": 3 * np.pi / 2,
}
amplitude_by_genre = {"Pop": 30, "Rock": 15, "Hip-Hop": 25, "Electronic": 35, "Jazz": 10, "Classical": 8}

rows = []
for genre in genres:
    trend = np.linspace(0, trend_by_genre[genre], len(months))
    seasonal = amplitude_by_genre[genre] * np.sin(np.linspace(0, 4 * np.pi, len(months)) + phase_by_genre[genre])
    noise = np.random.randn(len(months)).cumsum() * 5
    values = np.maximum(base_by_genre[genre] + trend + seasonal + noise, 10)
    rows.append(pd.DataFrame({TIME: months, GENRE: genre, HOURS: values}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "streamgraph-basic · python · altair · anyplot.ai"

# Area mark with a centered baseline (stack="center") and basis interpolation
chart = (
    alt.Chart(df)
    .mark_area(interpolate="basis", opacity=0.9)
    .encode(
        x=alt.X(TIME.translate(ESCAPE), type="temporal", title=TIME, axis=alt.Axis(format="%b %Y", labelAngle=-45)),
        y=alt.Y(
            HOURS.translate(ESCAPE),
            type="quantitative",
            title=HOURS,
            stack="center",
            axis=alt.Axis(labels=False, ticks=False),
        ),
        color=alt.Color(
            GENRE.translate(ESCAPE),
            type="nominal",
            title=GENRE,
            sort=None,
            scale=alt.Scale(domain=df[GENRE].unique().tolist(), range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right", padding=6),
        ),
        order=alt.Order(GENRE.translate(ESCAPE), type="nominal"),
        tooltip=[
            alt.Tooltip(TIME.translate(ESCAPE), type="temporal", title=TIME),
            alt.Tooltip(GENRE.translate(ESCAPE), type="nominal", title=GENRE),
            alt.Tooltip(HOURS.translate(ESCAPE), type="quantitative", title=HOURS, format=".1f"),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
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

chart.interactive().save(f"plot-{THEME}.html")
