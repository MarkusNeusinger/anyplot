"""anyplot.ai
depth-order-book: Order Book Depth Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic mapping: buy=green (pos 1), sell=red (pos 5)
BID_COLOR = "#009E73"  # Imprint position 1 — bids / buy side
ASK_COLOR = "#AE3030"  # Imprint position 5 — asks / sell side (semantic: loss/sell)

# Constants
BID, ASK = "bid", "ask"  # the two values of the side column

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (GRELVO)"  # role: quantity
SIDE = "Side"  # role: side

# Data: replace this block with your own table, for example df = pd.read_csv("order_book.csv")
# One row per resting price level; synthetic GRELVO/USD order book snapshot (invented coin), mid price near $60,000
np.random.seed(42)
n_levels = 50
bid_qty = np.abs(np.random.normal(2.0, 0.8, n_levels))
bid_qty += 0.05 * np.arange(n_levels)  # modest growth toward worse prices
bid_qty[18] += 12.0  # support wall
bid_qty[35] += 18.0  # major support wall
ask_qty = np.abs(np.random.normal(1.8, 0.9, n_levels))
ask_qty += 0.04 * np.arange(n_levels)
ask_qty[22] += 15.0  # resistance wall
df = pd.DataFrame(
    {
        PRICE: np.concatenate([59_995.0 - np.arange(n_levels) * 5.0, 60_005.0 + np.arange(n_levels) * 5.0]),
        QUANTITY: np.concatenate([bid_qty, ask_qty]),
        SIDE: [BID] * n_levels + [ASK] * n_levels,
    }
)

# Plot: reads only df and the constants above
# Cumulative quantity per side, accumulated from the best price outward
side_order = df.groupby(SIDE, sort=False)[PRICE].mean().sort_values().index  # lower-priced side first
bids = df[df[SIDE] == side_order[0]].sort_values(PRICE, ascending=False)
asks = df[df[SIDE] == side_order[-1]].sort_values(PRICE)
bid_cum = bids[QUANTITY].cumsum().to_numpy()
ask_cum = asks[QUANTITY].cumsum().to_numpy()
best_bid, best_ask = bids[PRICE].max(), asks[PRICE].min()
mid_price = (best_bid + best_ask) / 2
spread = best_ask - best_bid
tick = float(np.median(np.abs(np.diff(bids[PRICE]))))

# Staircase vertices, both sides in ascending price order (left to right).
# Every riser stands exactly at the price of its level. A bid plateau runs from its level
# to the left, to the next worse level; an ask plateau runs from its level to the right.
bid_prices = bids[PRICE].to_numpy()[::-1]
bid_edges = np.concatenate([[bid_prices[0] - (bid_prices[1] - bid_prices[0])], bid_prices])
bid_x = np.repeat(bid_edges, 2)
bid_y = np.concatenate([[0.0], np.repeat(bid_cum[::-1], 2), [0.0]])
ask_prices = asks[PRICE].to_numpy()
ask_x = np.repeat(ask_prices, 2)
ask_y = np.concatenate([[0.0], np.repeat(ask_cum[:-1], 2), [ask_cum[-1]]])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Bid area — descending staircase from left toward mid price
ax.fill_between(bid_x, bid_y, color=BID_COLOR, alpha=0.2, linewidth=0)
ax.fill_between(bid_x, bid_y, facecolor="none", edgecolor=BID_COLOR, linewidth=0.5, hatch="\\\\")
ax.plot(bid_x, bid_y, color=BID_COLOR, linewidth=2.0, solid_joinstyle="miter")

# Ask area — ascending staircase from mid price toward right
ax.fill_between(ask_x, ask_y, color=ASK_COLOR, alpha=0.2, linewidth=0)
ax.fill_between(ask_x, ask_y, facecolor="none", edgecolor=ASK_COLOR, linewidth=0.5, hatch="////")
ax.plot(ask_x, ask_y, color=ASK_COLOR, linewidth=2.0, solid_joinstyle="miter")

# Mid price dashed vertical line
ax.axvline(mid_price, color=INK_MUTED, linewidth=1.0, linestyle="--", alpha=0.7, zorder=5)

# Mid price annotation
y_top = max(bid_cum[-1], ask_cum[-1])
ax.annotate(
    f"Mid ${mid_price:,.2f}\nSpread ${spread:.2f}",
    xy=(mid_price + 5 * tick, y_top * 0.45),
    fontsize=7.5,
    color=INK_MUTED,
    ha="left",
    va="center",
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "boxstyle": "round,pad=0.35"},
)

# Style
title = "GRELVO/USD Order Book · depth-order-book · python · matplotlib · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12

ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(PRICE, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel("Cumulative Volume (GRELVO)", fontsize=10, color=INK, labelpad=6)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_ylim(bottom=0)

# Center the x-axis on mid price with balanced wings
wing = max(mid_price - bid_edges[0], ask_prices.max() - mid_price) * 1.05
ax.set_xlim(mid_price - wing, mid_price + wing)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

# Legend
bid_patch = mpatches.Patch(facecolor=BID_COLOR, edgecolor=BID_COLOR, alpha=0.7, hatch="\\\\", label="Bids (Buy)")
ask_patch = mpatches.Patch(facecolor=ASK_COLOR, edgecolor=ASK_COLOR, alpha=0.7, hatch="////", label="Asks (Sell)")
leg = ax.legend(
    handles=[bid_patch, ask_patch], fontsize=8, loc="upper center", ncol=2, framealpha=0.9, bbox_to_anchor=(0.5, 0.97)
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.19)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
