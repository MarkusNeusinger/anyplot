"""anyplot.ai
ecdf-basic: Basic ECDF Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os
import sys


# The file is named altair.py; remove its own directory from sys.path so
# `import altair` resolves to the library, not this script.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _HERE]
os.chdir(_HERE)  # saves (plot-*.png, plot-*.html) land in the implementations dir

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
LATENCY = "API response time (ms)"  # role: values
CUMULATIVE = "Cumulative proportion"  # derived below: share of observations <= each value

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
np.random.seed(42)
df = pd.DataFrame({LATENCY: np.clip(np.random.normal(loc=120, scale=35, size=250), 20, None)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
latency_field = LATENCY.translate(ESCAPE)

# cume_dist() computes the ECDF declaratively in Vega-Lite; step-after keeps the steps exact
chart = (
    alt.Chart(df)
    .transform_window(ecdf="cume_dist()", sort=[alt.SortField(latency_field)])
    .mark_line(interpolate="step-after", strokeWidth=3.5, color=BRAND)
    .encode(
        x=alt.X(latency_field, type="quantitative", title=LATENCY, scale=alt.Scale(nice=True)),
        y=alt.Y(
            "ecdf",
            type="quantitative",
            title=CUMULATIVE,
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(format=".0%", tickCount=11),
        ),
        tooltip=[
            alt.Tooltip(latency_field, type="quantitative", title=LATENCY, format=".1f"),
            alt.Tooltip("ecdf", type="quantitative", title=CUMULATIVE, format=".3f"),
        ],
    )
    .interactive()
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("ecdf-basic · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_axisX(grid=False)
    .configure_axisY(gridColor=INK, gridOpacity=0.13)
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
