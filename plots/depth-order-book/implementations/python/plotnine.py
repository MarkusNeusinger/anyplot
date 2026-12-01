""" anyplot.ai
depth-order-book: Order Book Depth Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_ribbon,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic: green=bids (buy), red=asks (sell)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BID_COLOR = IMPRINT_PALETTE[0]  # first series; green for bid/buy pressure
ASK_COLOR = IMPRINT_PALETTE[4]  # semantic anchor for loss/sell pressure

# Constants
N_NEAR = 12  # levels per side counted as the near-mid liquidity zone, drawn with a higher alpha

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (BTC)"  # role: quantity
SIDE = "Side"  # role: side
CUMULATIVE = "Cumulative Volume (BTC)"  # role: extra

# Data: replace this block with your own order book, for example df = pd.read_csv("order_book.csv")
np.random.seed(42)
n_levels = 50
best_bid, best_ask = 59_994.0, 60_006.0

bid_gaps = np.random.uniform(0.5, 4.0, n_levels - 1)
bid_prices = np.r_[best_bid, best_bid - np.cumsum(bid_gaps)]
bid_qtys = np.random.exponential(1.5, n_levels) * (1 + np.linspace(0, 2.0, n_levels))

ask_gaps = np.random.uniform(0.5, 4.0, n_levels - 1)
ask_prices = np.r_[best_ask, best_ask + np.cumsum(ask_gaps)]
ask_qtys = np.random.exponential(1.5, n_levels) * (1 + np.linspace(0, 2.0, n_levels))

df = pd.DataFrame(
    {
        PRICE: np.r_[bid_prices, ask_prices],
        QUANTITY: np.r_[bid_qtys, ask_qtys],
        SIDE: ["bid"] * n_levels + ["ask"] * n_levels,
    }
)

# Plot: reads only df and the constants above
# Cumulative quantity per side, accumulated from the best price outward
# The side with the lower prices is the bid side, whatever the table calls its two sides
sides = df.groupby(SIDE, sort=False)[PRICE].mean().sort_values().index
bids = df[df[SIDE] == sides[0]].sort_values(PRICE, ascending=False)
asks = df[df[SIDE] == sides[-1]].sort_values(PRICE) if len(sides) > 1 else df.iloc[0:0]
best_bid_price, best_ask_price = bids[PRICE].max(), asks[PRICE].min()
mid_price = np.nanmean([best_bid_price, best_ask_price])
spread = best_ask_price - best_bid_price

FLOOR = "Baseline"
LABEL = "Label"


def to_steps(side_df, label):
    """Left-continuous step expansion: each level holds its cumulative quantity until the next price."""
    prices = side_df[PRICE].to_numpy()
    cum = side_df[QUANTITY].cumsum().to_numpy()
    n = len(prices)
    step_x = np.empty(max(2 * n - 1, 0))
    step_x[::2] = prices
    step_x[1::2] = prices[1:]
    step_y = np.empty(max(2 * n - 1, 0))
    step_y[::2] = cum
    step_y[1::2] = cum[:-1]
    return pd.DataFrame({PRICE: step_x, CUMULATIVE: step_y, FLOOR: 0.0, LABEL: label})


bid_steps = to_steps(bids, "Bids")
ask_steps = to_steps(asks, "Asks")
bid_near = bid_steps.iloc[: 2 * N_NEAR - 1].iloc[::-1]
ask_near = ask_steps.iloc[: 2 * N_NEAR - 1]
# Bid steps run from the best bid downward; plotnine sorts lines by x, so hand them over in ascending price order
bid_steps = bid_steps.iloc[::-1]

y_max = np.nanmax([bid_steps[CUMULATIVE].max(), ask_steps[CUMULATIVE].max()])

# "Bids" / "Asks" labels sit at half depth along each side
bid_mid, ask_mid = len(bids) // 2, len(asks) // 2
bid_label = pd.DataFrame(
    {
        PRICE: bids[PRICE].iloc[bid_mid : bid_mid + 1],
        CUMULATIVE: bids[QUANTITY].cumsum().iloc[bid_mid : bid_mid + 1] * 0.45,
        LABEL: "Bids",
    }
)
ask_label = pd.DataFrame(
    {
        PRICE: asks[PRICE].iloc[ask_mid : ask_mid + 1],
        CUMULATIVE: asks[QUANTITY].cumsum().iloc[ask_mid : ask_mid + 1] * 0.45,
        LABEL: "Asks",
    }
)

title = "depth-order-book · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * (67 / len(title) if len(title) > 67 else 1.0)))

plot = (
    ggplot(aes(x=PRICE))
    # Full depth fills — base alpha
    + geom_ribbon(aes(ymin=FLOOR, ymax=CUMULATIVE), data=bid_steps, fill=BID_COLOR, alpha=0.25)
    + geom_ribbon(aes(ymin=FLOOR, ymax=CUMULATIVE), data=ask_steps, fill=ASK_COLOR, alpha=0.25)
    # Near-mid-price zone — elevated alpha for visual hierarchy
    + geom_ribbon(aes(ymin=FLOOR, ymax=CUMULATIVE), data=bid_near, fill=BID_COLOR, alpha=0.35)
    + geom_ribbon(aes(ymin=FLOOR, ymax=CUMULATIVE), data=ask_near, fill=ASK_COLOR, alpha=0.35)
    # Outline strokes
    + geom_line(aes(y=CUMULATIVE), data=bid_steps, color=BID_COLOR, size=0.9)
    + geom_line(aes(y=CUMULATIVE), data=ask_steps, color=ASK_COLOR, size=0.9)
    # Mid-price reference
    + geom_vline(xintercept=mid_price, color=INK_MUTED, linetype="dashed", size=0.5)
    + annotate(
        "text",
        x=mid_price + 5,
        y=y_max * 0.97,
        label=f"${mid_price:,.0f}",
        color=INK_MUTED,
        size=9,
        ha="left",
        va="top",
    )
    + annotate(
        "text",
        x=mid_price + 5,
        y=y_max * 0.87,
        label=f"Spread: ${spread:.0f}",
        color=INK_MUTED,
        size=9,
        ha="left",
        va="top",
    )
    + geom_text(aes(y=CUMULATIVE, label=LABEL), data=bid_label, color=BID_COLOR, size=10, fontweight="bold")
    + geom_text(aes(y=CUMULATIVE, label=LABEL), data=ask_label, color=ASK_COLOR, size=10, fontweight="bold")
    + scale_x_continuous(labels=lambda breaks: [f"${x:,.0f}" for x in breaks])
    + scale_y_continuous(labels=lambda breaks: [f"{int(x)}" for x in breaks], expand=(0.01, 0, 0.08, 0))
    + coord_cartesian(xlim=(df[PRICE].min() - 5, df[PRICE].max() + 5), ylim=(0, y_max * 1.06))
    + labs(x=PRICE, y=CUMULATIVE, title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(color=INK, size=title_size),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
