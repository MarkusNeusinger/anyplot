"""anyplot.ai
depth-order-book: Order Book Depth Chart
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os
import sys


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, Label, NumeralTickFormatter, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BID = "bid"  # side value of a resting buy order
ASK = "ask"  # side value of a resting sell order
# Semantic colors: bid = green (buy/support, Imprint position 1), ask = red (sell/resistance, Imprint position 5)
SIDE_COLOR = {BID: IMPRINT_PALETTE[0], ASK: IMPRINT_PALETTE[4]}
SIDE_LABEL = {BID: "Bids", ASK: "Asks"}

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Volume (BTC)"  # role: quantity
SIDE = "Side"  # role: side

# Data: replace this block with your own table, for example df = pd.read_csv("order_book.csv")
# BTC/USD snapshot, 50 levels per side, $1 tick increments, one row per resting price level
np.random.seed(42)
mid_price = 60_000.0
spread = 12.0
n_levels = 50

bid_prices = mid_price - spread / 2 - np.arange(n_levels)
ask_prices = mid_price + spread / 2 + np.arange(n_levels)

# Volume grows away from mid price (deeper liquidity at worse prices)
bid_qty = 0.05 + np.arange(1, n_levels + 1) * 0.15 + np.random.exponential(0.3, n_levels)
ask_qty = 0.05 + np.arange(1, n_levels + 1) * 0.15 + np.random.exponential(0.3, n_levels)

# Liquidity walls at specific levels
bid_qty[15] += 8.0
bid_qty[30] += 5.0
ask_qty[12] += 7.5
ask_qty[28] += 4.0

df = pd.DataFrame(
    {
        PRICE: np.concatenate([bid_prices, ask_prices]),
        QUANTITY: np.concatenate([bid_qty, ask_qty]),
        SIDE: [BID] * n_levels + [ASK] * n_levels,
    }
)

# Plot: reads only df and the constants above
# A side is bid-like when it sits below the middle of all prices; its cumulative sum starts at its
# best price, the one nearest the mid, and runs outward
sides = {}
for side, rows in df.groupby(SIDE, sort=False):
    is_bid = rows[PRICE].mean() < df[PRICE].mean()
    rows = rows.sort_values(PRICE, ascending=not is_bid)
    sides[side] = (rows[PRICE].to_numpy(), rows[QUANTITY].cumsum().to_numpy(), is_bid)
best_bid = max((prices[0] for prices, _, is_bid in sides.values() if is_bid), default=df[PRICE].median())
best_ask = min((prices[0] for prices, _, is_bid in sides.values() if not is_bid), default=df[PRICE].median())
mid = (best_bid + best_ask) / 2
gap = best_ask - best_bid
max_cum = max(cum[-1] for _, cum, _ in sides.values())
price_min, price_max = df[PRICE].min(), df[PRICE].max()
pad = (price_max - price_min) * 0.0545

# Title: scaled for length
title = "BTC/USD Order Book Depth · depth-order-book · python · bokeh · anyplot.ai"
n_chars = len(title)
title_fontsize = f"{max(34, round(50 * 67 / n_chars))}pt"

# Figure
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PRICE,
    y_axis_label=f"Cumulative {QUANTITY}",
    toolbar_location=None,
    x_range=Range1d(price_min - pad, price_max + pad),
    y_range=Range1d(0, max_cum * 1.12),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Step areas: fill polygon plus solid staircase outline, one pair per side
for i, (side, (prices, cum, _)) in enumerate(sides.items()):
    x_step = np.repeat(prices, 2)
    y_step = np.concatenate([[0.0], np.repeat(cum, 2)[:-1]])
    p.patch(
        x=np.append(x_step, prices[-1]),
        y=np.append(y_step, 0.0),
        fill_color=SIDE_COLOR.get(side, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
        fill_alpha=0.25,
        line_color=None,
    )
    p.line(
        x=x_step,
        y=y_step,
        line_color=SIDE_COLOR.get(side, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
        line_width=3.5,
        line_alpha=0.95,
    )

# Spread gap highlight: BoxAnnotation covers the bid-ask spread region
p.add_layout(BoxAnnotation(left=best_bid, right=best_ask, fill_color=INK_MUTED, fill_alpha=0.07, line_color=None))

# Mid price dashed vertical line
p.add_layout(
    Span(location=mid, dimension="height", line_color=INK_SOFT, line_dash="dashed", line_width=2.5, line_alpha=0.65)
)

# Mid price and spread annotations: secondary info uses smaller text for hierarchy
p.add_layout(
    Label(
        x=mid,
        x_offset=20,
        y=max_cum * 0.88,
        text=f"Mid: ${mid:,.0f}",
        text_font_size="22pt",
        text_color=INK_SOFT,
        text_align="left",
        background_fill_color=None,
    )
)
p.add_layout(
    Label(
        x=mid,
        x_offset=20,
        y=max_cum * 0.78,
        text=f"Spread: ${gap:.0f}",
        text_font_size="20pt",
        text_color=INK_MUTED,
        text_align="left",
        background_fill_color=None,
    )
)

# Side labels: direct labeling on each curve, 44% of the way out from the mid
for i, (side, (prices, cum, _)) in enumerate(sides.items()):
    k = int(len(prices) * 0.44)
    p.add_layout(
        Label(
            x=prices[k],
            y=cum[k] + max_cum * 0.05,
            text=SIDE_LABEL.get(side, str(side)),
            text_font_size="42pt",
            text_color=SIDE_COLOR.get(side, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
            text_align="center",
            text_font_style="bold",
            background_fill_color=None,
        )
    )

# Theme chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = title_fontsize
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
# Remove all axis spine lines for a clean open look — data and tick labels provide structure
p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.xaxis.formatter = NumeralTickFormatter(format="0,0")

# Save HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome (Selenium)
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
# CDP override forces an exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
