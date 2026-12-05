""" anyplot.ai
point-and-figure-basic: Point and Figure Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-05
"""

import os
import sys


# Prevent the script's own directory from shadowing the 'altair' package
sys.path = [p for p in sys.path if not p.endswith("/python")]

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

# Imprint palette: position 1 for X (bullish), red for O (bearish)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BULL_COLOR = IMPRINT_PALETTE[0]
BEAR_COLOR = IMPRINT_PALETTE[4]
SUPPORT_COLOR = IMPRINT_PALETTE[2]
RESIST_COLOR = IMPRINT_PALETTE[3]

# Constants
BOX_SHARE = 0.02  # box size as a share of the median close, to one significant digit
REVERSAL = 3  # boxes of reverse movement that start a new column

# Columns: set these to your table's column names
DATE = "Date"  # role: date
HIGH = "High price ($)"  # role: high
LOW = "Low price ($)"  # role: low
CLOSE = "Close price ($)"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_days = 300
returns = np.random.normal(0.0005, 0.02, n_days)
close_prices = 100 * np.cumprod(1 + returns)
df = pd.DataFrame(
    {
        DATE: pd.date_range("2024-01-01", periods=n_days, freq="D"),
        HIGH: close_prices * 1.01,
        LOW: close_prices * 0.99,
        CLOSE: close_prices,
    }
)

# Plot: reads only df and the constants above
COLUMN = "Column (Reversals)"
PRICE = "Price ($)"
SYMBOL = "Symbol"
KIND = "Direction"
BULL_LABEL = "X rising"
BEAR_LABEL = "O falling"
TREND = "Trend line"
SUPPORT_LABEL = "Support (rising)"
RESIST_LABEL = "Resistance (falling)"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Box size scales with the price level ($2 for the sample)
BOX_SIZE = float(f"{df[CLOSE].median() * BOX_SHARE:.1g}")

# Build P&F columns from the closing prices
close = df[CLOSE].to_numpy()
pf_data = []
col = 0
direction = None
current_price = close[0]
col_start = round(current_price / BOX_SIZE) * BOX_SIZE

for price in close[1:]:
    if direction is None:
        if price >= col_start + BOX_SIZE:
            direction = "X"
            boxes_up = int((price - col_start) / BOX_SIZE)
            for b in range(boxes_up + 1):
                pf_data.append({COLUMN: col, PRICE: col_start + b * BOX_SIZE, SYMBOL: "X", KIND: BULL_LABEL})
            current_price = col_start + boxes_up * BOX_SIZE
        elif price <= col_start - BOX_SIZE:
            direction = "O"
            boxes_down = int((col_start - price) / BOX_SIZE)
            for b in range(boxes_down + 1):
                pf_data.append({COLUMN: col, PRICE: col_start - b * BOX_SIZE, SYMBOL: "O", KIND: BEAR_LABEL})
            current_price = col_start - boxes_down * BOX_SIZE
    elif direction == "X":
        if price >= current_price + BOX_SIZE:
            boxes_up = int((price - current_price) / BOX_SIZE)
            for b in range(1, boxes_up + 1):
                pf_data.append({COLUMN: col, PRICE: current_price + b * BOX_SIZE, SYMBOL: "X", KIND: BULL_LABEL})
            current_price += boxes_up * BOX_SIZE
        elif price <= current_price - REVERSAL * BOX_SIZE:
            col += 1
            boxes_down = int((current_price - price) / BOX_SIZE)
            new_start = current_price - BOX_SIZE
            for b in range(boxes_down):
                pf_data.append({COLUMN: col, PRICE: new_start - b * BOX_SIZE, SYMBOL: "O", KIND: BEAR_LABEL})
            current_price = new_start - (boxes_down - 1) * BOX_SIZE
            direction = "O"
    else:
        if price <= current_price - BOX_SIZE:
            boxes_down = int((current_price - price) / BOX_SIZE)
            for b in range(1, boxes_down + 1):
                pf_data.append({COLUMN: col, PRICE: current_price - b * BOX_SIZE, SYMBOL: "O", KIND: BEAR_LABEL})
            current_price -= boxes_down * BOX_SIZE
        elif price >= current_price + REVERSAL * BOX_SIZE:
            col += 1
            boxes_up = int((price - current_price) / BOX_SIZE)
            new_start = current_price + BOX_SIZE
            for b in range(boxes_up):
                pf_data.append({COLUMN: col, PRICE: new_start + b * BOX_SIZE, SYMBOL: "X", KIND: BULL_LABEL})
            current_price = new_start + (boxes_up - 1) * BOX_SIZE
            direction = "X"

pf_df = pd.DataFrame(pf_data, columns=[COLUMN, PRICE, SYMBOL, KIND])
max_col = int(pf_df[COLUMN].max())

# 45-degree support line: ascends one box per column from the lowest O
o_df = pf_df[pf_df[SYMBOL] == "O"]
sup_col = int(o_df.loc[o_df[PRICE].idxmin(), COLUMN])
sup_price = float(o_df[PRICE].min())
support_df = pd.DataFrame({COLUMN: np.arange(sup_col, max_col + 1)})
support_df[PRICE] = sup_price + (support_df[COLUMN] - sup_col) * BOX_SIZE

# 45-degree resistance line: descends one box per column from the highest X
x_df = pf_df[pf_df[SYMBOL] == "X"]
res_col = int(x_df.loc[x_df[PRICE].idxmax(), COLUMN])
res_price = float(x_df[PRICE].max())
resist_df = pd.DataFrame({COLUMN: np.arange(res_col, max_col + 1)})
resist_df[PRICE] = res_price - (resist_df[COLUMN] - res_col) * BOX_SIZE

# One row of the grid per box: the y domain spans one box beyond every mark and line
all_prices = pd.concat([pf_df[PRICE], support_df[PRICE], resist_df[PRICE]])
y_lo = all_prices.min() - BOX_SIZE
y_hi = all_prices.max() + BOX_SIZE
box_ticks = [float(v) for v in np.arange(y_lo, y_hi + BOX_SIZE / 2, BOX_SIZE)]

TITLE = "point-and-figure-basic · python · altair · anyplot.ai"
SUBTITLE = f"Box Size: ${BOX_SIZE:g} | Reversal: {REVERSAL} boxes"

col_field = COLUMN.translate(ESCAPE)
price_field = PRICE.translate(ESCAPE)

price_axis = alt.Axis(values=box_ticks, format="$.0f", labelOverlap=False)
price_scale = alt.Scale(domain=[y_lo, y_hi], nice=False)

pf_marks = (
    alt.Chart(pf_df)
    .mark_text(fontSize=17, fontWeight="bold")
    .encode(
        x=alt.X(col_field, type="ordinal", title=COLUMN, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(price_field, type="quantitative", title=PRICE, scale=price_scale, axis=price_axis),
        text=alt.Text(SYMBOL.translate(ESCAPE), type="nominal"),
        color=alt.Color(
            KIND.translate(ESCAPE),
            type="nominal",
            title=KIND,
            sort=None,
            scale=alt.Scale(domain=[BULL_LABEL, BEAR_LABEL], range=[BULL_COLOR, BEAR_COLOR]),
        ),
        tooltip=[
            alt.Tooltip(col_field, type="ordinal", title=COLUMN),
            alt.Tooltip(price_field, type="quantitative", title=PRICE, format="$.2f"),
            alt.Tooltip(SYMBOL.translate(ESCAPE), type="nominal", title=SYMBOL),
        ],
    )
)

support_df[TREND] = SUPPORT_LABEL
resist_df[TREND] = RESIST_LABEL
trend_df = pd.concat([support_df, resist_df], ignore_index=True)

trend_layer = (
    alt.Chart(trend_df)
    .mark_line(strokeDash=[5, 3], strokeWidth=2, opacity=0.8)
    .encode(
        x=alt.X(col_field, type="ordinal"),
        y=alt.Y(price_field, type="quantitative", scale=price_scale, axis=price_axis),
        color=alt.Color(
            TREND.translate(ESCAPE),
            type="nominal",
            title=TREND,
            sort=None,
            scale=alt.Scale(domain=[SUPPORT_LABEL, RESIST_LABEL], range=[SUPPORT_COLOR, RESIST_COLOR]),
        ),
        detail=alt.Detail(TREND.translate(ESCAPE), type="nominal"),
    )
)

chart = (
    alt.layer(pf_marks, trend_layer)
    .resolve_scale(color="independent")
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=16, subtitle=SUBTITLE, subtitleFontSize=11),
    )
    .interactive()
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
    .configure_legend(
        labelFontSize=10,
        titleFontSize=12,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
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
