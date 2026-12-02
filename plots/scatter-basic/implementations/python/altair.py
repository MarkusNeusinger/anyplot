""" anyplot.ai
scatter-basic: Basic Scatter Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-02
"""

import os
import sys


# Remove script directory from sys.path so the altair package resolves, not this file
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the single series
BRAND = "#009E73"

# Columns: set these to your table's column names
HOURS = "Study Hours per Week"  # role: x
SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
n = 180
study_hours = np.random.uniform(1, 12, n)
exam_scores = np.clip(40 + study_hours * 4.2 + np.random.normal(0, 12.0, n), 30, 100)
df = pd.DataFrame({HOURS: study_hours, SCORE: exam_scores})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_lo, x_hi = df[HOURS].min(), df[HOURS].max()
y_lo, y_hi = df[SCORE].min(), df[SCORE].max()
x_pad = (x_hi - x_lo) * 0.05
y_pad = (y_hi - y_lo) * 0.05

chart = (
    alt.Chart(df)
    .mark_circle(size=200, opacity=0.7, color=BRAND, stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=alt.X(
            HOURS.translate(ESCAPE),
            type="quantitative",
            title=HOURS,
            scale=alt.Scale(domain=[x_lo - x_pad, x_hi + x_pad], nice=False),
            axis=alt.Axis(tickCount=6, ticks=False, labelPadding=10, titlePadding=14, domain=False),
        ),
        y=alt.Y(
            SCORE.translate(ESCAPE),
            type="quantitative",
            title=SCORE,
            scale=alt.Scale(domain=[y_lo - y_pad, y_hi + y_pad], nice=False),
            axis=alt.Axis(tickCount=8, ticks=False, labelPadding=10, titlePadding=14, domain=False),
        ),
        tooltip=[
            alt.Tooltip(HOURS.translate(ESCAPE), type="quantitative", title=HOURS, format=".1f"),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE, format=".1f"),
        ],
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "scatter-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="normal",
            color=INK,
            anchor="start",
            offset=16,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
        gridColor=INK,
        gridOpacity=0.10,
        gridWidth=0.8,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Centre on the exact target canvas if vl-convert landed off size (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
