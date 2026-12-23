""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKER_SHAPES = [
    "circle",
    "square",
    "diamond",
    "triangle-up",
    "triangle-down",
    "cross",
    "triangle-left",
    "triangle-right",
]

# Constants: the semantic differential rating scale
SCALE_MIN = 1
SCALE_MAX = 7
NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Low end (rating 1)"  # role: left_pole
RIGHT_POLE = "High end (rating 7)"  # role: right_pole
GROUP = "Grocery chain"  # role: group
MEAN_RATING = "Mean rating"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("store_image_survey.csv")
pairs = [
    ("expensive", "affordable"),
    ("cramped", "spacious"),
    ("cluttered", "tidy"),
    ("narrow range", "wide range"),
    ("low quality", "high quality"),
    ("stale produce", "fresh produce"),
    ("slow checkout", "fast checkout"),
    ("unhelpful staff", "helpful staff"),
    ("old-fashioned", "modern"),
    ("impersonal", "welcoming"),
]
ratings = {
    "Brightway Grocers": [2.4, 5.8, 6.1, 5.2, 6.3, 6.4, 4.1, 5.9, 5.7, 5.5],
    "Pennywise Market": [6.5, 3.1, 3.4, 4.6, 3.9, 4.2, 5.6, 3.6, 3.3, 3.0],
    "Cornerstone Foods": [4.3, 3.9, 5.2, 2.8, 5.5, 5.9, 4.4, 6.2, 2.6, 6.3],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, GROUP: chain, MEAN_RATING: values[i]}
        for chain, values in ratings.items()
        for i, (left, right) in enumerate(pairs)
    ]
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
row_sort = alt.EncodingSortField(field=ITEM_ORDER.translate(ESCAPE), op="min", order="ascending")
title = "profile-semantic-differential · python · altair · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))

x_scale = alt.Scale(domain=[SCALE_MIN, SCALE_MAX], nice=False, padding=18)
x_axis = alt.Axis(
    values=list(range(SCALE_MIN, SCALE_MAX + 1)),
    labelExpr=f"datum.value == {NEUTRAL} ? datum.label + ' · neutral' : datum.label",
    grid=True,
    gridOpacity=0.08,
)
x_title = f"{MEAN_RATING} ({SCALE_MIN} to {SCALE_MAX} scale)"
x_enc = alt.X(MEAN_RATING.translate(ESCAPE), type="quantitative", title=x_title, scale=x_scale, axis=x_axis)
color_enc = alt.Color(
    GROUP.translate(ESCAPE), type="nominal", title=GROUP, sort=None, scale=alt.Scale(range=IMPRINT_PALETTE)
)
shape_enc = alt.Shape(
    GROUP.translate(ESCAPE), type="nominal", title=GROUP, sort=None, scale=alt.Scale(range=MARKER_SHAPES)
)

neutral_rule = (
    alt.Chart(pd.DataFrame({"neutral": [NEUTRAL]}))
    .mark_rule(color=INK_MUTED, strokeDash=[6, 4], strokeWidth=1.5, opacity=0.7)
    .encode(x=alt.X("neutral", type="quantitative", scale=x_scale, axis=x_axis, title=x_title))
)

# Profile lines carry the right-hand pole words on a right axis
profiles = (
    alt.Chart(df)
    .mark_line(strokeWidth=3, interpolate="linear", opacity=0.9)
    .encode(
        x=x_enc,
        y=alt.Y(
            RIGHT_POLE.translate(ESCAPE),
            type="ordinal",
            sort=row_sort,
            title=RIGHT_POLE,
            axis=alt.Axis(orient="right", grid=False, labelFontSize=13, labelColor=INK, labelPadding=8),
        ),
        stroke=alt.Stroke(
            GROUP.translate(ESCAPE), type="nominal", sort=None, scale=alt.Scale(range=IMPRINT_PALETTE), legend=None
        ),
        detail=alt.Detail(GROUP.translate(ESCAPE), type="nominal"),
        order=alt.Order(ITEM_ORDER.translate(ESCAPE), type="quantitative"),
    )
)

# Markers at each group's mean rating carry the left-hand pole words on a left axis
markers = (
    alt.Chart(df)
    .mark_point(size=260, filled=True, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=alt.Y(
            LEFT_POLE.translate(ESCAPE),
            type="ordinal",
            sort=row_sort,
            title=LEFT_POLE,
            axis=alt.Axis(orient="left", grid=True, gridOpacity=0.1, labelFontSize=13, labelColor=INK, labelPadding=8),
        ),
        color=color_enc,
        shape=shape_enc,
        tooltip=[
            alt.Tooltip(GROUP.translate(ESCAPE), title=GROUP),
            alt.Tooltip(LEFT_POLE.translate(ESCAPE), title=LEFT_POLE),
            alt.Tooltip(RIGHT_POLE.translate(ESCAPE), title=RIGHT_POLE),
            alt.Tooltip(MEAN_RATING.translate(ESCAPE), title=MEAN_RATING, format=".1f"),
        ],
    )
)

chart = (
    alt.layer(neutral_rule, profiles, markers)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight=600, anchor="middle", offset=14),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        ticks=False,
        gridColor=INK,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_axisY(domain=False)
    .configure_title(color=INK)
    .configure_legend(
        orient="bottom",
        direction="horizontal",
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=12,
        symbolSize=200,
        symbolStrokeWidth=1.5,
        columnPadding=24,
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
