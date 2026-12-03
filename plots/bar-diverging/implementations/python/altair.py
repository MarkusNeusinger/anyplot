"""anyplot.ai
bar-diverging: Diverging Bar Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Sentiment polarity is the semantic exception of the Imprint palette:
# brand green for positive, the red anchor (position 5) for negative
POSITIVE_COLOR = IMPRINT_PALETTE[0]
NEGATIVE_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Net Satisfaction Score"  # role: value
SENTIMENT = "Sentiment"  # role: extra
MAGNITUDE = "Magnitude"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Customer Service",
            "Engineering",
            "Sales",
            "Marketing",
            "HR",
            "Finance",
            "Operations",
            "IT Support",
            "R&D",
            "Quality Assurance",
            "Legal",
            "Logistics",
        ],
        SCORE: [42, 35, 28, 15, 8, -5, -12, -18, -25, -32, -38, -45],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
data = df.copy()
data[SENTIMENT] = (data[SCORE] >= 0).map({True: "Positive", False: "Negative"})
data[MAGNITUDE] = data[SCORE].abs()
data = data.sort_values(SCORE, ascending=True)
limit = data[MAGNITUDE].max() * 1.3

# Hover selection highlights one bar at a time in the exported HTML (genuine
# altair/vega-lite interactivity, not a static-image simulation)
hover = alt.selection_point(on="pointerover", fields=[DEPARTMENT.translate(ESCAPE)], empty=False)

# Opacity scales with magnitude so the most extreme scores pull the eye
# before the near-neutral ones
bars = (
    alt.Chart(data)
    .mark_bar(cornerRadius=3)
    .encode(
        x=alt.X(
            SCORE.translate(ESCAPE),
            type="quantitative",
            title=SCORE,
            axis=alt.Axis(titleFontSize=12, labelFontSize=10, tickCount=10),
            scale=alt.Scale(domain=[-limit, limit]),
        ),
        y=alt.Y(
            DEPARTMENT.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=alt.EncodingSortField(field=SCORE.translate(ESCAPE), order="ascending"),
            axis=alt.Axis(labelFontSize=10),
        ),
        color=alt.Color(
            SENTIMENT.translate(ESCAPE),
            type="nominal",
            title=SENTIMENT,
            scale=alt.Scale(domain=["Positive", "Negative"], range=[POSITIVE_COLOR, NEGATIVE_COLOR]),
            legend=alt.Legend(
                titleFontSize=10, labelFontSize=10, orient="bottom-right", offset=8, padding=8, symbolStrokeWidth=0
            ),
        ),
        opacity=alt.Opacity(
            MAGNITUDE.translate(ESCAPE), type="quantitative", scale=alt.Scale(range=[0.55, 1.0]), legend=None
        ),
        stroke=alt.value(INK),
        strokeWidth=alt.condition(hover, alt.value(2.5), alt.value(0)),
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), type="nominal", title=DEPARTMENT),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE),
        ],
    )
    .add_params(hover)
)

# Zero baseline rule across the full span of the bars
zero_line = alt.Chart(pd.DataFrame({"zero": [0]})).mark_rule(color=INK_SOFT, strokeWidth=2).encode(x="zero:Q")

chart = (
    (bars + zero_line)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("bar-diverging · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        grid=True,
        gridOpacity=0.15,
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK, anchor="middle")
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save as PNG, then fit to the exact canonical canvas (never crop)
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
