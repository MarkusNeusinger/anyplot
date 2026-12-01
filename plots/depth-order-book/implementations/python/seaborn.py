"""anyplot.ai
depth-order-book: Order Book Depth Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os
import sys


# Remove this script's directory from sys.path so 'import seaborn' finds the installed
# library rather than this file (Python adds the script dir to sys.path[0] automatically)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Semantic colors — bid=green (buy/bullish), ask=red (sell/bearish)
BID_COLOR = "#009E73"  # Imprint palette position 1, brand green — buy side
ASK_COLOR = "#AE3030"  # Imprint palette position 5, matte red — sell side

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
BID_SIDE = "bid"  # value of the side column that marks buy orders
ASK_SIDE = "ask"  # value of the side column that marks sell orders

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (BTC)"  # role: quantity
SIDE = "Side"  # role: side
CUMULATIVE = "Cumulative Volume (BTC)"  # role: extra

# Data: BTC/USD order book snapshot (synthetic); replace with your own table, for example df = pd.read_csv("book.csv")
np.random.seed(42)
mid_price = 60_000.0
n_levels = 40
tick = 5.0  # $5 per price level
bid_qty = np.abs(np.random.normal(2.0, 1.0, n_levels))
bid_qty[14:17] += 16.0  # support wall at ~59925
ask_qty = np.abs(np.random.normal(2.0, 1.0, n_levels))
ask_qty[17:20] += 20.0  # resistance wall at ~60090
df = pd.DataFrame(
    {
        PRICE: np.concatenate(
            [mid_price - 5.0 - tick * np.arange(n_levels), mid_price + 5.0 + tick * np.arange(n_levels)]
        ),
        QUANTITY: np.concatenate([bid_qty, ask_qty]),
        SIDE: [BID_SIDE] * n_levels + [ASK_SIDE] * n_levels,
    }
)

# Plot: reads only df and the constants above
# Cumulative quantity per side, accumulated from the best price outward
bids = df[df[SIDE] == BID_SIDE].sort_values(PRICE, ascending=False)
asks = df[df[SIDE] == ASK_SIDE].sort_values(PRICE)
bids[CUMULATIVE] = bids[QUANTITY].cumsum()
bids = bids.iloc[::-1]  # ascending price for left-to-right steps
asks[CUMULATIVE] = asks[QUANTITY].cumsum()
best_bid = bids[PRICE].max()
best_ask = asks[PRICE].min()
mid = (best_bid + best_ask) / 2
spread = best_ask - best_bid

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Dark mode: raise fill alpha so areas remain visible against near-black background
FILL_ALPHA = 0.22 if THEME == "light" else 0.35

# Bid area: semi-transparent fill + solid step outline via seaborn lineplot
ax.fill_between(bids[PRICE], bids[CUMULATIVE], step="post", alpha=FILL_ALPHA, color=BID_COLOR)
sns.lineplot(
    data=bids, x=PRICE, y=CUMULATIVE, drawstyle="steps-post", ax=ax, color=BID_COLOR, linewidth=1.8, label="Bids (Buy)"
)

# Ask area: semi-transparent fill + solid step outline via seaborn lineplot
ax.fill_between(asks[PRICE], asks[CUMULATIVE], step="post", alpha=FILL_ALPHA, color=ASK_COLOR)
sns.lineplot(
    data=asks, x=PRICE, y=CUMULATIVE, drawstyle="steps-post", ax=ax, color=ASK_COLOR, linewidth=1.8, label="Asks (Sell)"
)

# Mid price dashed vertical line
ax.axvline(mid, color=INK_SOFT, linestyle="--", linewidth=1.0, alpha=0.7)

# Annotate mid price and spread
y_top = max(bids[CUMULATIVE].max(), asks[CUMULATIVE].max())
ax.annotate(
    f"Mid: ${mid:,.0f}\nSpread: ${spread:.0f}",
    xy=(mid, y_top * 0.80),
    ha="center",
    va="top",
    fontsize=8,
    color=INK_MUTED,
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8, "alpha": 0.9},
)

# Style
title = "depth-order-book · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(PRICE, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(CUMULATIVE, fontsize=10, color=INK, labelpad=6)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_ylim(bottom=0)

legend = ax.legend(fontsize=8, framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

fig.subplots_adjust(left=0.10, right=0.97, top=0.92, bottom=0.13)

# Save to the script's own directory (no bbox_inches='tight' — see seaborn library guide)
plt.savefig(os.path.join(_script_dir, f"plot-{THEME}.png"), dpi=400, facecolor=PAGE_BG)
plt.close()
