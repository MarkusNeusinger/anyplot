"""anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: start dots take position 1, end dots position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BEFORE = "Before"  # role: start_value
AFTER = "After"  # role: end_value
PERIOD = "Policy change"  # role: extra
SCORE = "Employee Satisfaction Score (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Customer Support", "Engineering", "Sales", "Marketing", "HR"]
        + ["Finance", "Operations", "Legal", "R&D", "IT"],
        BEFORE: [52, 61, 58, 65, 72, 68, 55, 74, 63, 59],
        AFTER: [78, 82, 76, 81, 85, 79, 64, 81, 69, 64],
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
GAIN = "gain"
LABEL = "label"
df[GAIN] = df[AFTER] - df[BEFORE]
df[LABEL] = df[GAIN].map(lambda g: f"{g:+g} pts")
dots = pd.melt(df, id_vars=[DEPARTMENT, GAIN], value_vars=[BEFORE, AFTER], var_name=PERIOD, value_name=SCORE)

title = "Employee Satisfaction · dumbbell-basic · python · altair · anyplot.ai"
n = len(title)
title_fontsize = round(16 * (67 / n)) if n > 67 else 16

lo, hi = dots[SCORE].min(), dots[SCORE].max()
x_scale = alt.Scale(domain=[lo - 7, hi + 7])
y_sort = alt.EncodingSortField(field=GAIN, order="ascending")


y_enc = alt.Y(DEPARTMENT.translate(ESCAPE), type="nominal", sort=y_sort, title=None)


# Connecting lines (theme-adaptive subtle ink)
lines = (
    alt.Chart(df)
    .mark_rule(strokeWidth=3, color=INK_SOFT, opacity=0.45)
    .encode(
        y=y_enc,
        x=alt.X(BEFORE.translate(ESCAPE), type="quantitative", scale=x_scale),
        x2=alt.X2(AFTER.translate(ESCAPE)),
    )
)

# Dots for start / end values
points = (
    alt.Chart(dots)
    .mark_circle(size=350, opacity=1.0, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        y=y_enc,
        x=alt.X(
            SCORE.translate(ESCAPE),
            type="quantitative",
            scale=x_scale,
            title=SCORE,
            axis=alt.Axis(tickMinStep=5, tickCount=10),
        ),
        color=alt.Color(
            PERIOD.translate(ESCAPE),
            type="nominal",
            title=PERIOD,
            scale=alt.Scale(domain=[BEFORE, AFTER], range=IMPRINT_PALETTE),
            legend=alt.Legend(labelFontSize=10, titleFontSize=12),
        ),
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), type="nominal", title=DEPARTMENT),
            alt.Tooltip(PERIOD.translate(ESCAPE), type="nominal", title=PERIOD),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE),
        ],
    )
)

# Gain labels right of each end dot
gain_labels = (
    alt.Chart(df)
    .mark_text(align="left", dx=14, fontSize=11, fontWeight="bold", clip=False, color=INK_SOFT)
    .encode(
        y=y_enc,
        x=alt.X(AFTER.translate(ESCAPE), type="quantitative", scale=x_scale),
        text=alt.Text(LABEL, type="nominal"),
    )
)

chart = (
    (lines + points + gain_labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=title_fontsize, color=INK, anchor="start", offset=16),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        domainOpacity=0,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=10)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad to the exact 3200×1800 canvas if vl-convert lands off target (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
