""" anyplot.ai
depth-order-book: Order Book Depth Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic: green=bid (buy/gain), red=ask (sell/loss)
BID_COLOR = "#009E73"  # Imprint position 1 — buy-side
ASK_COLOR = "#AE3030"  # Imprint matte-red semantic anchor — sell-side

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (NUBRIK)"  # role: quantity
SIDE = "Side"  # role: side
CUMULATIVE = "Cumulative Volume (NUBRIK)"  # role: extra

# Data: NUBRIK/USD synthetic order book snapshot
# Replace this block with your own table, for example df = pd.read_csv("order_book.csv")
np.random.seed(42)
n_levels = 50
tick = 8.0
levels = np.arange(n_levels)
bid_prices = 60_000.0 - 6.0 - levels * tick
ask_prices = 60_000.0 + 6.0 + levels * tick
bid_qtys = np.random.exponential(0.4, n_levels) + 0.04 * levels
ask_qtys = np.random.exponential(0.4, n_levels) + 0.04 * levels

# Synthetic order walls: support ~$200 below mid, resistance ~$150 above
bid_qtys[25:27] += 7.5
ask_qtys[19:21] += 9.0

df = pd.DataFrame(
    {
        PRICE: np.concatenate([bid_prices, ask_prices]),
        QUANTITY: np.concatenate([bid_qtys, ask_qtys]),
        SIDE: ["bid"] * n_levels + ["ask"] * n_levels,
    }
)

# Plot
# Each side accumulates from its best price (nearest the mid price) outward; the side nearer the low prices is the bid
fig = go.Figure()
best_prices = []
curves = []
for side, rows in df.groupby(SIDE, sort=False):
    is_bid = rows[PRICE].mean() <= df[PRICE].mean()
    rows = rows.sort_values(PRICE, ascending=not is_bid)  # best price first
    cumulative = rows[QUANTITY].cumsum()
    best_prices.append(rows[PRICE].iloc[0])
    curves.append((is_bid, rows, cumulative))

    color = BID_COLOR if is_bid else ASK_COLOR
    fill = "rgba(0,158,115,0.18)" if is_bid else "rgba(174,48,48,0.18)"
    # Step curves run in ascending price order. A level's step stands at its own price:
    # asks hold a plateau to the right of it, bids to the left of it (down to the next worse level).
    if is_bid:
        prices, volume = rows[PRICE].to_numpy()[::-1], cumulative.to_numpy()[::-1]
        step_x = np.repeat(prices, 2)[:-1]
        step_y = np.concatenate([volume[:1], np.repeat(volume[1:], 2)])
    else:
        step_x, step_y = rows[PRICE].to_numpy(), cumulative.to_numpy()
    fig.add_trace(
        go.Scatter(
            x=step_x,
            y=step_y,
            name="Bid (Buy)" if is_bid else "Ask (Sell)",
            mode="lines",
            line=dict(color=color, width=2.5, shape="linear" if is_bid else "hv"),
            hovertemplate="%{y:.2f} NUBRIK<extra></extra>",
            fill="tozeroy",
            fillcolor=fill,
        )
    )

mid_price = (min(best_prices) + max(best_prices)) / 2
spread = max(best_prices) - min(best_prices)
y_max = max(c.max() for _, _, c in curves) * 1.10
x_half = df[PRICE].sub(mid_price).abs().max() * 1.018  # equal reach on both sides of the mid price
price_fmt = ",.2f" if spread < 1 else ",.0f"  # a spread under one dollar keeps its cents
title = "NUBRIK/USD Order Book · depth-order-book · python · plotly · anyplot.ai"

# Order walls: the level holding the largest resting order on each side
for is_bid, rows, cumulative in curves:
    wall = rows[QUANTITY].to_numpy().argmax()
    color = BID_COLOR if is_bid else ASK_COLOR
    fig.add_annotation(
        x=rows[PRICE].iloc[wall],
        y=cumulative.iloc[wall],
        text="Support Wall" if is_bid else "Resistance Wall",
        showarrow=True,
        arrowhead=2,
        arrowcolor=color,
        arrowwidth=1.5,
        font=dict(size=11, color=color),
        ax=45 if is_bid else -45,
        ay=-90,
    )

# Mid-price dashed vertical line
fig.add_shape(
    type="line", x0=mid_price, y0=0, x1=mid_price, y1=y_max, line=dict(color=INK_SOFT, width=1.5, dash="dash")
)

# Mid-price annotation box
fig.add_annotation(
    x=mid_price,
    y=y_max * 0.92,
    text=f"Mid: {mid_price:{price_fmt}}  |  Spread: {spread:{price_fmt}}",
    showarrow=False,
    font=dict(size=10, color=INK),
    align="center",
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=5,
)

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title=dict(text=title, font=dict(size=16, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        title=dict(text=PRICE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        tickprefix="$",
        tickformat=price_fmt,
        hoverformat=price_fmt,
        range=[mid_price - x_half, mid_price + x_half],
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=GRID,
        showgrid=True,
        showline=True,
    ),
    yaxis=dict(
        title=dict(text=CUMULATIVE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=GRID,
        showgrid=True,
        showline=True,
        range=[0, y_max],
    ),
    legend=dict(
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(size=10, color=INK_SOFT),
        orientation="h",
        x=0.5,
        y=0.80,
        xanchor="center",
        yanchor="top",
    ),
    margin=dict(l=80, r=40, t=60, b=60),
    hovermode="x unified",
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
