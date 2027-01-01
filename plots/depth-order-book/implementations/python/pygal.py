""" anyplot.ai
depth-order-book: Order Book Depth Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
"""

import os
import sys

import numpy as np
import pandas as pd


# Prevent the local pygal.py from shadowing the installed pygal package
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import pygal
from pygal.style import Style


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette; semantic exception: green for bids (buy), red for asks (sell)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BID_COLOR = IMPRINT_PALETTE[0]
ASK_COLOR = IMPRINT_PALETTE[4]

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (BTC)"  # role: quantity
SIDE = "Side"  # role: side

# Data: replace this block with your own table, for example df = pd.read_csv("order_book.csv")
# Synthetic BTC/USD order book snapshot, mid price $60,000, $10 tick, 50 levels per side
np.random.seed(42)
n_levels = 50
tick = 10

bid_qtys = np.random.exponential(scale=2.5, size=n_levels) + 0.3
ask_qtys = np.random.exponential(scale=2.5, size=n_levels) + 0.3

# Order walls at key price levels
bid_qtys[[9, 24, 38]] *= [6, 8, 5]
ask_qtys[[11, 27, 41]] *= [7, 9, 4]

df = pd.DataFrame(
    {
        PRICE: np.concatenate([59_995 - np.arange(n_levels) * tick, 60_005 + np.arange(n_levels) * tick]),
        QUANTITY: np.concatenate([bid_qtys, ask_qtys]),
        SIDE: ["bid"] * n_levels + ["ask"] * n_levels,
    }
)

# Plot: reads only df and the constants above
# Cumulative volume from the best price outward, per side
# Sides are split at the median price, so the code does not depend on the labels in the side column
book = df.dropna(subset=[PRICE]).copy()
book[QUANTITY] = book[QUANTITY].fillna(0.0)
split = book[PRICE].median()
bids = book[book[PRICE] < split].sort_values(PRICE, ascending=False)
asks = book[book[PRICE] >= split].sort_values(PRICE, ascending=True)
bid_px = bids[PRICE].to_numpy()
ask_px = asks[PRICE].to_numpy()
bid_cum = bids[QUANTITY].cumsum().to_numpy()
ask_cum = asks[QUANTITY].cumsum().to_numpy()

mid_price = (bid_px[0] + ask_px[0]) / 2
spread = ask_px[0] - bid_px[0]
max_vol = max(bid_cum[-1], ask_cum[-1])

# Bid staircase, left (worst price) to right (best price): the height at a price
# is the volume resting at that price or better
bid_step = []
for k in range(len(bid_px) - 1, -1, -1):
    bid_step.append((float(bid_px[k]), float(bid_cum[k])))
    bid_step.append((float(bid_px[k]), float(bid_cum[k - 1]) if k > 0 else 0.0))

# Ask staircase, left (best price) to right (worst price)
ask_step = [(float(ask_px[0]), 0.0)]
for k in range(len(ask_px)):
    ask_step.append((float(ask_px[k]), float(ask_cum[k])))
    if k < len(ask_px) - 1:
        ask_step.append((float(ask_px[k + 1]), float(ask_cum[k])))

# Largest resting order on each side, marked where its step tops out
bid_wall = int(np.argmax(bids[QUANTITY].to_numpy()))
ask_wall = int(np.argmax(asks[QUANTITY].to_numpy()))
bid_wall_dot = {
    "value": (float(bid_px[bid_wall]), float(bid_cum[bid_wall])),
    "label": f"{bids[QUANTITY].iloc[bid_wall]:.0f} BTC",
}
ask_wall_dot = {
    "value": (float(ask_px[ask_wall]), float(ask_cum[ask_wall])),
    "label": f"{asks[QUANTITY].iloc[ask_wall]:.0f} BTC",
}

# Style
title = "BTC/USD Order Book · depth-order-book · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BID_COLOR, ASK_COLOR, INK_MUTED, BID_COLOR, ASK_COLOR),
    opacity=0.5,
    opacity_hover=0.85,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=40,
    value_colors=(INK, INK, INK, INK, INK),
    stroke_width=3.0,
    dots_size=40,
)

# Chart
chart = pygal.XY(
    width=3200,
    height=1800,
    fill=True,
    show_dots=False,
    print_labels=True,
    show_x_guides=False,
    show_y_guides=True,
    x_label_rotation=30,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=40,
    style=custom_style,
    title=title,
    x_title=PRICE,
    y_title="Cumulative Volume (BTC)",
)

chart.add("Bids", bid_step)
chart.add("Asks", ask_step)
# Mid price line, dashed, labelled directly at its top (a legend box would not match a line)
chart.add(
    None,
    [
        (float(mid_price), 0.0),
        {"value": (float(mid_price), float(max_vol) * 1.05), "label": f"Mid ${mid_price:,.0f} (Δ${spread:,.0f})"},
    ],
    fill=False,
    show_dots=True,
    dots_size=1,
    stroke_style={"width": 3, "dasharray": "12,6", "linecap": "round"},
)


# Dot callouts at the largest resting order on each side, labelled directly
def wall_tip(p):
    return f"{p[1]:,.0f} BTC cumulative at ${p[0]:,.0f}"


chart.add(None, [bid_wall_dot], fill=False, show_dots=True, stroke=False, dots_size=30, formatter=wall_tip)
chart.add(None, [ask_wall_dot], fill=False, show_dots=True, stroke=False, dots_size=30, formatter=wall_tip)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
