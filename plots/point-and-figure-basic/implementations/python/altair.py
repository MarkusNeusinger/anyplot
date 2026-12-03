"""anyplot.ai
point-and-figure-basic: Point and Figure Chart
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-20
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

# Imprint palette: X columns take position 1, O columns the red, support and resistance blue and ochre
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BULL_COLOR = IMPRINT_PALETTE[0]
BEAR_COLOR = IMPRINT_PALETTE[4]
SUPPORT_COLOR = IMPRINT_PALETTE[2]
RESIST_COLOR = IMPRINT_PALETTE[3]

# Constants
BOX_SIZE = 2.0  # price step of one box, in dollars
REVERSAL = 3  # boxes the price must turn back to start a new column

# Columns: set these to your table's column names
DATE = "Date"  # role: date
HIGH = "High ($)"  # role: high
LOW = "Low ($)"  # role: low
CLOSE = "Close ($)"  # role: close
COLUMN = "Column (Reversals)"  # role: extra
PRICE = "Price ($)"  # role: extra
SYMBOL = "Symbol"  # role: extra
DIRECTION = "Direction"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_days = 300
returns = np.random.normal(0.0005, 0.02, n_days)
close = 100 * np.cumprod(1 + returns)
spread = np.random.uniform(0.002, 0.012, (2, n_days))
df = pd.DataFrame(
    {
        DATE: pd.date_range("2024-01-01", periods=n_days, freq="D"),
        HIGH: close * (1 + spread[0]),
        LOW: close * (1 - spread[1]),
        CLOSE: close,
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Build the P&F columns from the closing prices
prices = df[CLOSE].to_numpy()
rows = []
col = 0
direction = None
current_price = prices[0]
col_start = round(current_price / BOX_SIZE) * BOX_SIZE

for price in prices[1:]:
    if direction is None:
        if price >= col_start + BOX_SIZE:
            direction = "X"
            boxes_up = int((price - col_start) / BOX_SIZE)
            rows += [(col, col_start + b * BOX_SIZE, "X") for b in range(boxes_up + 1)]
            current_price = col_start + boxes_up * BOX_SIZE
        elif price <= col_start - BOX_SIZE:
            direction = "O"
            boxes_down = int((col_start - price) / BOX_SIZE)
            rows += [(col, col_start - b * BOX_SIZE, "O") for b in range(boxes_down + 1)]
            current_price = col_start - boxes_down * BOX_SIZE
    elif direction == "X":
        if price >= current_price + BOX_SIZE:
            boxes_up = int((price - current_price) / BOX_SIZE)
            rows += [(col, current_price + b * BOX_SIZE, "X") for b in range(1, boxes_up + 1)]
            current_price += boxes_up * BOX_SIZE
        elif price <= current_price - REVERSAL * BOX_SIZE:
            col += 1
            boxes_down = int((current_price - price) / BOX_SIZE)
            new_start = current_price - BOX_SIZE
            rows += [(col, new_start - b * BOX_SIZE, "O") for b in range(boxes_down)]
            current_price = new_start - (boxes_down - 1) * BOX_SIZE
            direction = "O"
    else:
        if price <= current_price - BOX_SIZE:
            boxes_down = int((current_price - price) / BOX_SIZE)
            rows += [(col, current_price - b * BOX_SIZE, "O") for b in range(1, boxes_down + 1)]
            current_price -= boxes_down * BOX_SIZE
        elif price >= current_price + REVERSAL * BOX_SIZE:
            col += 1
            boxes_up = int((price - current_price) / BOX_SIZE)
            new_start = current_price + BOX_SIZE
            rows += [(col, new_start + b * BOX_SIZE, "X") for b in range(boxes_up)]
            current_price = new_start + (boxes_up - 1) * BOX_SIZE
            direction = "X"

pf = pd.DataFrame(rows, columns=[COLUMN, PRICE, SYMBOL])
pf[DIRECTION] = pf[SYMBOL].map({"X": "X  rising", "O": "O  falling"})
last_col = int(pf[COLUMN].max())

# 45-degree support line: rises one box per column from the lowest O
low_o = pf[pf[SYMBOL] == "O"].nsmallest(1, PRICE).iloc[0]
sup_cols = np.arange(int(low_o[COLUMN]), last_col + 1)
support = pd.DataFrame({COLUMN: sup_cols, PRICE: low_o[PRICE] + (sup_cols - low_o[COLUMN]) * BOX_SIZE})

# 45-degree resistance line: falls one box per column from the highest X
high_x = pf[pf[SYMBOL] == "X"].nlargest(1, PRICE).iloc[0]
res_cols = np.arange(int(high_x[COLUMN]), last_col + 1)
resist = pd.DataFrame({COLUMN: res_cols, PRICE: high_x[PRICE] - (res_cols - high_x[COLUMN]) * BOX_SIZE})

TITLE = "point-and-figure-basic · python · altair · anyplot.ai"
SUBTITLE = f"Box Size: ${BOX_SIZE:.0f} | Reversal: {REVERSAL} boxes"

x_enc = alt.X(
    COLUMN.translate(ESCAPE),
    type="ordinal",
    title=COLUMN,
    axis=alt.Axis(labelAngle=0, labelFontSize=12, titleFontSize=14),
)
y_enc = alt.Y(
    PRICE.translate(ESCAPE),
    type="quantitative",
    title=PRICE,
    scale=alt.Scale(domain=[pf[PRICE].min() - BOX_SIZE, pf[PRICE].max() + BOX_SIZE], nice=False),
    axis=alt.Axis(labelFontSize=12, titleFontSize=14, format="$.0f", tickMinStep=BOX_SIZE),
)

pf_marks = (
    alt.Chart(pf)
    .mark_text(fontSize=18, fontWeight="bold")
    .encode(
        x=x_enc,
        y=y_enc,
        text=alt.Text(SYMBOL.translate(ESCAPE), type="nominal"),
        color=alt.Color(
            DIRECTION.translate(ESCAPE),
            type="nominal",
            title=DIRECTION,
            sort=None,
            scale=alt.Scale(domain=["X  rising", "O  falling"], range=[BULL_COLOR, BEAR_COLOR]),
            legend=alt.Legend(symbolType="square", symbolSize=140),
        ),
        tooltip=[
            alt.Tooltip(COLUMN.translate(ESCAPE), type="ordinal", title="Column"),
            alt.Tooltip(PRICE.translate(ESCAPE), type="quantitative", title="Price", format="$.2f"),
            alt.Tooltip(SYMBOL.translate(ESCAPE), type="nominal", title=SYMBOL),
        ],
    )
)

support_layer = (
    alt.Chart(support)
    .mark_line(strokeDash=[5, 3], strokeWidth=1.5, color=SUPPORT_COLOR, opacity=0.7)
    .encode(x=x_enc, y=y_enc)
)

resist_layer = (
    alt.Chart(resist)
    .mark_line(strokeDash=[5, 3], strokeWidth=1.5, color=RESIST_COLOR, opacity=0.7)
    .encode(x=x_enc, y=y_enc)
)

chart = (
    alt.layer(pf_marks, support_layer, resist_layer)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=16, subtitle=SUBTITLE, subtitleFontSize=12),
    )
    .interactive()
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.12, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT)
    .configure_legend(
        labelFontSize=12,
        titleFontSize=12,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        padding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
