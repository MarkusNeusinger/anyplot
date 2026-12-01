"""anyplot.ai
depth-order-book: Order Book Depth Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import importlib
import os
import sys


# Remove script directory from sys.path so `altair` resolves to the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: bid and ask keep their finance colors (semantic exception), any other side takes the palette
SEMANTIC = {"Bid (Buy)": "#009E73", "Ask (Sell)": "#AE3030"}
FILL_OPACITY = 0.35 if THEME == "light" else 0.5

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (BTC)"  # role: quantity
SIDE = "Order side"  # role: side
CUMULATIVE = "Cumulative volume (BTC)"  # role: extra

# Data: replace this block with your own order book, for example df = pd.read_csv("order_book.csv")
np.random.seed(42)
best_bid, best_ask, n_levels = 59_990, 60_010, 50

# 50 bid levels (59941 to 59990) and 50 ask levels (60010 to 60059), $1 apart
bid_prices = np.arange(best_bid - n_levels + 1, best_bid + 1)
bid_qty = 0.3 + np.random.exponential(scale=0.9, size=n_levels)
bid_qty[5] += 12.0  # large support wall near the best bid
bid_qty[24] += 9.0  # mid-depth support wall
bid_qty[40] += 6.0  # deeper support level

ask_prices = np.arange(best_ask, best_ask + n_levels)
ask_qty = 0.3 + np.random.exponential(scale=0.9, size=n_levels)
ask_qty[10] += 11.0  # resistance wall near the best ask
ask_qty[28] += 8.5  # mid-depth resistance wall
ask_qty[42] += 5.5  # deeper resistance level

df = pd.DataFrame(
    {
        PRICE: np.concatenate([bid_prices, ask_prices]),
        QUANTITY: np.concatenate([bid_qty, ask_qty]),
        SIDE: ["Bid (Buy)"] * n_levels + ["Ask (Sell)"] * n_levels,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
price_mid = df[PRICE].median()

# Cumulative quantity per side, accumulated from the best price nearest the middle outward
sides = list(df[SIDE].unique())
frames = []
bid_like = []
for side in sides:
    part = df[df[SIDE] == side].sort_values(PRICE).copy()
    is_bid = part[PRICE].median() < price_mid
    qty = part[QUANTITY].astype(float)
    part[CUMULATIVE] = qty[::-1].cumsum()[::-1] if is_bid else qty.cumsum()
    frames.append(part)
    bid_like.append(is_bid)

cum_all = pd.concat(frames)
price_lo, price_hi = df[PRICE].min(), df[PRICE].max()
x_pad = (price_hi - price_lo) * 0.08
x_domain = [price_lo - x_pad, price_hi + x_pad]
y_max = cum_all[CUMULATIVE].max() * 1.08

side_colors = [SEMANTIC.get(side, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, side in enumerate(sides)]
color = alt.Color(
    SIDE.translate(ESCAPE), type="nominal", title=SIDE, sort=None, scale=alt.Scale(domain=sides, range=side_colors)
)

# One step area per side: a bid holds its value toward lower prices, an ask toward higher prices
layers = []
for part, is_bid in zip(frames, bid_like, strict=True):
    layers.append(
        alt.Chart(part)
        .mark_area(
            interpolate="step-before" if is_bid else "step-after", fillOpacity=FILL_OPACITY, line={"strokeWidth": 2.5}
        )
        .encode(
            x=alt.X(
                PRICE.translate(ESCAPE),
                type="quantitative",
                title=PRICE,
                axis=alt.Axis(format=",.0f", labelAngle=0, tickCount=10, grid=False),
                scale=alt.Scale(domain=x_domain),
            ),
            y=alt.Y(
                CUMULATIVE.translate(ESCAPE), type="quantitative", title=CUMULATIVE, scale=alt.Scale(domain=[0, y_max])
            ),
            color=color,
            tooltip=[
                alt.Tooltip(SIDE.translate(ESCAPE), title=SIDE),
                alt.Tooltip(PRICE.translate(ESCAPE), title=PRICE, format=",.0f"),
                alt.Tooltip(CUMULATIVE.translate(ESCAPE), title=CUMULATIVE, format=".2f"),
            ],
        )
    )

# Dashed mid-price rule and its annotation, drawn only when both sides exist
if any(bid_like) and not all(bid_like):
    top_bid = max(p[PRICE].max() for p, b in zip(frames, bid_like, strict=True) if b)
    low_ask = min(p[PRICE].min() for p, b in zip(frames, bid_like, strict=True) if not b)
    mid_price = (top_bid + low_ask) / 2
    spread = low_ask - top_bid
    mid_df = pd.DataFrame(
        {PRICE: [mid_price], "label_y": [y_max * 0.96], "rule_top": [y_max * 0.95], "rule_base": [0.0]}
    )
    layers.append(
        alt.Chart(mid_df)
        .mark_rule(strokeDash=[5, 3], strokeWidth=1.5, color=INK_MUTED, opacity=0.8)
        .encode(
            x=alt.X(PRICE.translate(ESCAPE), type="quantitative", scale=alt.Scale(domain=x_domain)),
            y=alt.Y("rule_base", type="quantitative", scale=alt.Scale(domain=[0, y_max])),
            y2="rule_top",
        )
    )
    layers.append(
        alt.Chart(mid_df)
        .mark_text(
            text=f"Mid: ${mid_price:,.0f} | Spread: ${spread:,.0f}", color=INK_SOFT, fontSize=11, align="center", dy=-4
        )
        .encode(
            x=alt.X(PRICE.translate(ESCAPE), type="quantitative", scale=alt.Scale(domain=x_domain)),
            y=alt.Y("label_y", type="quantitative", scale=alt.Scale(domain=[0, y_max])),
        )
    )

# Style
title = "BTC/USD Order Book · depth-order-book · python · altair · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title))))

chart = (
    alt.layer(*layers)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.TitleParams(text=title, fontSize=title_fontsize, color=INK),
    )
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
    .configure_title(color=INK, fontSize=title_fontsize)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit to the canvas as a whole, never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
