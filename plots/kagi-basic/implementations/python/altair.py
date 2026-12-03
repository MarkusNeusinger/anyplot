""" anyplot.ai
kagi-basic: Basic Kagi Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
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

# Imprint palette: yang takes position 1, yin the red
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
YANG_COLOR = IMPRINT_PALETTE[0]  # bullish
YIN_COLOR = IMPRINT_PALETTE[4]  # bearish

# Constants
REVERSAL_PCT = 0.04  # a Kagi line turns only after a move of this share against its direction
YANG_LABEL = "Yang (bullish)"
YIN_LABEL = "Yin (bearish)"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
CLOSE = "Price ($)"  # role: close
LINE_INDEX = "Line index"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_days = 250
returns = np.random.normal(0.0005, 0.02, n_days)
df = pd.DataFrame({DATE: pd.date_range("2024-01-01", periods=n_days, freq="D"), CLOSE: 100 * np.cumprod(1 + returns)})

# Plot: reads only df and the constants above
prices = df[CLOSE].to_numpy()

# Pass 1: columns of the Kagi line as [start, end] price levels, one column per reversal
columns = [[prices[0], prices[0]]]
direction = 0  # 1 = up, -1 = down, 0 = not yet decided
for price in prices[1:]:
    start, end = columns[-1]
    if direction == 0:
        if price >= end * (1 + REVERSAL_PCT) or price <= end * (1 - REVERSAL_PCT):
            direction = 1 if price > end else -1
            columns[-1][1] = price
    elif direction * (price - end) > 0:
        columns[-1][1] = price  # extend the current column
    elif direction * (end - price) >= end * REVERSAL_PCT:
        columns.append([end, price])  # reversal: new column starts at the shoulder or waist
        direction = -direction

# Pass 2: segments, switching yang/yin where the line crosses the previous shoulder or waist
segments = []
yang = True
for k, (start, end) in enumerate(columns):
    if k > 0:  # horizontal shoulder or waist joining the previous column
        segments.append({"x": k - 1, "y": start, "x2": k, "y2": start, "yang": yang})
    if k == 0 or start == end:
        segments.append({"x": k, "y": start, "x2": k, "y2": end, "yang": yang})
        continue
    going_up = end > start
    level = columns[k - 2][1] if k >= 2 else columns[0][0]  # previous shoulder (up) or waist (down)
    crosses = (going_up and not yang and end > level >= start) or (not going_up and yang and end < level <= start)
    if crosses:
        segments.append({"x": k, "y": start, "x2": k, "y2": level, "yang": yang})
        yang = going_up
        segments.append({"x": k, "y": level, "x2": k, "y2": end, "yang": yang})
    else:
        segments.append({"x": k, "y": start, "x2": k, "y2": end, "yang": yang})

segments_df = pd.DataFrame(segments)
segments_df["trend"] = segments_df["yang"].map({True: YANG_LABEL, False: YIN_LABEL})

trend_domain = [YANG_LABEL, YIN_LABEL]
chart = (
    alt.Chart(segments_df)
    .mark_rule(strokeCap="square")
    .encode(
        x=alt.X(
            "x",
            type="quantitative",
            title=LINE_INDEX,
            scale=alt.Scale(domain=[-0.5, segments_df["x2"].max() + 0.5], nice=False),
            axis=alt.Axis(tickMinStep=1, format="d"),
        ),
        x2="x2",
        y=alt.Y("y", type="quantitative", title=CLOSE, scale=alt.Scale(zero=False)),
        y2="y2",
        color=alt.Color(
            "trend",
            type="nominal",
            title="Trend",
            sort=None,
            scale=alt.Scale(domain=trend_domain, range=[YANG_COLOR, YIN_COLOR]),
        ),
        strokeWidth=alt.StrokeWidth(
            "trend", type="nominal", title="Trend", sort=None, scale=alt.Scale(domain=trend_domain, range=[5, 1.5])
        ),
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("kagi-basic · python · altair · anyplot.ai", fontSize=16),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_title(anchor="middle", color=INK)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=11,
        symbolType="stroke",
        symbolSize=400,
        padding=6,
    )
)

# Save as PNG and HTML with theme-suffixed filenames
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas safeguard: pad (never crop) to the 3200 x 1800 target
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
