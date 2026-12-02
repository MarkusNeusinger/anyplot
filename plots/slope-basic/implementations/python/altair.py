""" anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Created: 2026-12-02
"""

import os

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

# Imprint palette: position 1 = increase, position 5 (semantic red) = decrease
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
INCREASE, DECREASE = "Increase", "Decrease"

# Columns: set these to your table's column names
PRODUCT = "Product"  # role: entity
START = "Q1"  # role: value_start
END = "Q4"  # role: value_end
VALUE_LABEL = "Sales (units)"  # role: extra
PERIOD = "Period"  # role: extra
DIRECTION = "Direction"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        PRODUCT: [
            "Webcam",
            "Speaker",
            "Charger",
            "Monitor",
            "Headphones",
            "Keyboard",
            "Tablet",
            "Mouse",
            "Laptop",
            "Phone",
        ],
        START: [190, 310, 400, 490, 580, 680, 780, 890, 1010, 1150],
        END: [400, 190, 310, 580, 780, 490, 890, 680, 1150, 1010],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
df[DIRECTION] = np.where(df[END] >= df[START], INCREASE, DECREASE)
long = df.melt(id_vars=[PRODUCT, DIRECTION], value_vars=[START, END], var_name=PERIOD, value_name=VALUE_LABEL)

x = alt.X(
    PERIOD.translate(ESCAPE), type="nominal", title=None, sort=None, axis=alt.Axis(labelAngle=0, labelFontSize=14)
)
y = alt.Y(
    VALUE_LABEL.translate(ESCAPE),
    type="quantitative",
    title=VALUE_LABEL,
    scale=alt.Scale(zero=False),
    axis=alt.Axis(labelFontSize=12, titleFontSize=14),
)
direction_color = alt.Color(
    DIRECTION.translate(ESCAPE),
    type="nominal",
    title=DIRECTION,
    sort=None,
    scale=alt.Scale(domain=[INCREASE, DECREASE], range=[IMPRINT_PALETTE[0], IMPRINT_PALETTE[4]]),
)
detail = alt.Detail(PRODUCT.translate(ESCAPE), type="nominal")

lines = alt.Chart(long).mark_line(strokeWidth=3.5, opacity=0.9).encode(x=x, y=y, color=direction_color, detail=detail)
points = alt.Chart(long).mark_circle(size=220, opacity=1).encode(x=x, y=y, color=direction_color)


name = alt.Text(PRODUCT.translate(ESCAPE), type="nominal")
labels_start = (
    alt.Chart(long[long[PERIOD] == START])
    .mark_text(align="right", dx=-14, fontSize=13, color=INK)
    .encode(x=x, y=y, text=name)
)
labels_end = (
    alt.Chart(long[long[PERIOD] == END])
    .mark_text(align="left", dx=14, fontSize=13, color=INK)
    .encode(x=x, y=y, text=name)
)

chart = (
    alt.layer(lines, points, labels_start, labels_end)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("slope-basic · python · altair · anyplot.ai", fontSize=18, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.12, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=13,
        orient="top-right",
        padding=8,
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
