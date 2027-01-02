""" anyplot.ai
depth-order-book: Order Book Depth Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_point,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic exception: bid=green (buy/gain), ask=red (sell/loss)
BID_COLOR = "#009E73"  # Imprint position 1 — green for bids
ASK_COLOR = "#AE3030"  # Imprint position 5 — red for asks (semantic: loss/sell)

# Constants
FILL_ALPHA = 0.30 if THEME == "light" else 0.42  # higher in dark mode keeps the ask area legible on near-black

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (MIRDAX)"  # role: quantity
SIDE = "Side"  # role: side
CUMULATIVE = "Cumulative Volume (MIRDAX)"  # derived below from quantity, per side, outward from the mid price

# Data: replace this block with your own table, for example df = pd.read_csv("order_book.csv")
np.random.seed(42)
mid_price = 60_000.0
spread = 10.0  # $10 bid-ask spread
n_levels = 50  # price levels per side
tick = 10.0  # price increment per level

levels = np.arange(n_levels)
# Quantities grow away from mid price; add liquidity walls for realism
bid_quantities = np.random.exponential(scale=1.5, size=n_levels) + 0.3 * levels / n_levels * 10
ask_quantities = np.random.exponential(scale=1.5, size=n_levels) + 0.3 * levels / n_levels * 10
bid_quantities[12] += 18.0
ask_quantities[8] += 14.0

df = pd.DataFrame(
    {
        PRICE: np.concatenate([mid_price - spread / 2 - levels * tick, mid_price + spread / 2 + levels * tick]),
        QUANTITY: np.concatenate([bid_quantities, ask_quantities]),
        SIDE: ["bid"] * n_levels + ["ask"] * n_levels,
    }
)

# Plot: reads only df and the constants above
# The lower-priced side is the bid book, the higher-priced side the ask book
sides = df.groupby(SIDE)[PRICE].mean().sort_values().index.tolist()
labels = [f"{side.capitalize()}s" for side in sides]
side_colors = {labels[0]: BID_COLOR, labels[-1]: ASK_COLOR}
best_bid = df.loc[df[SIDE] == sides[0], PRICE].max()
best_ask = df.loc[df[SIDE] == sides[-1], PRICE].min()
mid = (best_bid + best_ask) / 2
spread_usd = best_ask - best_bid

# Cumulative quantity per side, accumulating from the best price outward, then a staircase.
# Each step stands at the price of its own level and the plateau runs from there to the next
# worse level: to the left on the bid side, to the right on the ask side.
steps, levels_ = [], []
for i, side in enumerate(sides):
    is_bid = i == 0
    book = df[df[SIDE] == side].sort_values(PRICE, ascending=not is_bid)
    cum = book[QUANTITY].cumsum().to_numpy()
    prices = book[PRICE].to_numpy()
    levels_.append(
        pd.DataFrame(
            {
                PRICE: prices,
                CUMULATIVE: cum,
                SIDE: labels[i],
                "price_text": [f"${p:,.0f}" for p in prices],
                "volume_text": [f"{c:,.1f} MIRDAX" for c in cum],
            }
        )
    )
    if is_bid:  # ascending price for the area; the plateau of a level ends at its own price
        prices, cum = prices[::-1], cum[::-1]
        x, y = np.repeat(prices, 2)[:-1], np.repeat(cum, 2)[1:]
    else:  # the plateau of a level starts at its own price
        x = np.empty(2 * len(prices) - 1)
        y = np.empty(2 * len(prices) - 1)
        x[0::2], x[1::2] = prices, prices[1:]
        y[0::2], y[1::2] = cum, cum[:-1]
    steps.append(pd.DataFrame({PRICE: x, CUMULATIVE: y, SIDE: labels[i]}))
bid_steps, ask_steps = steps[0], steps[-1]
bid_levels, ask_levels = levels_[0], levels_[-1]

# Title font scaling
title = "depth-order-book · python · letsplot · anyplot.ai"
default_title_size = 16
n_chars = len(title)
title_size = round(default_title_size * 67 / n_chars) if n_chars > 67 else default_title_size
title_size = max(title_size, 11)

spread_text = f"{spread_usd:,.2f}" if spread_usd < 1 else f"{spread_usd:,.0f}"
mid_label = f"MIRDAX/USD — Mid: ${mid:,.0f}  |  Spread: ${spread_text}"


# Interactive tooltips for HTML export: one box per price level, showing the drawn plateau
def level_tooltip(label):
    return layer_tooltips().title(label).line("Price|@price_text").line("Volume|@volume_text")


# anyplot theme — panel_border=blank + axis_line gives L-shaped frame (top/right removed)
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major=element_line(color=RULE, size=0.3),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    axis_tooltip=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=title_size),
    plot_subtitle=element_text(color=INK_MUTED, size=10),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
)

# Plot — fill mapped to "side" drives the legend; fixed color keeps outlines solid
plot = (
    ggplot()
    + geom_area(
        mapping=aes(x=PRICE, y=CUMULATIVE, fill=SIDE, color=SIDE),
        data=bid_steps,
        alpha=FILL_ALPHA,
        size=0.8,
        tooltips="none",
    )
    + geom_area(
        mapping=aes(x=PRICE, y=CUMULATIVE, fill=SIDE, color=SIDE),
        data=ask_steps,
        alpha=FILL_ALPHA,
        size=0.8,
        tooltips="none",
    )
    + geom_point(
        mapping=aes(x=PRICE, y=CUMULATIVE),
        data=bid_levels,
        color=BID_COLOR,
        alpha=0,
        size=6,
        tooltips=level_tooltip(labels[0]),
    )
    + geom_point(
        mapping=aes(x=PRICE, y=CUMULATIVE),
        data=ask_levels,
        color=ASK_COLOR,
        alpha=0,
        size=6,
        tooltips=level_tooltip(labels[-1]),
    )
    + geom_vline(xintercept=mid, color=INK_MUTED, size=0.6, linetype="dashed", tooltips="none")
    + scale_color_manual(values=side_colors, breaks=labels)
    + scale_fill_manual(values=side_colors, breaks=labels)
    + scale_x_continuous(name=PRICE)
    + scale_y_continuous(name=CUMULATIVE, limits=[0, None])
    + labs(title=title, subtitle=mid_label)
    + anyplot_theme
    + ggsize(800, 450)
)

# Save — use path="." so files land in the working directory, not lets-plot-images/
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
