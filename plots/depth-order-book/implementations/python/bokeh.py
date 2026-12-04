""" anyplot.ai
depth-order-book: Order Book Depth Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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

# Semantic colors — bid=green (buy/support), ask=red (sell/resistance)
BID_COLOR = "#009E73"  # Imprint position 1
ASK_COLOR = "#AE3030"  # Imprint position 5, semantic anchor for sell/loss

# Constants
BID, ASK = "Bid", "Ask"  # side names the order book uses
SIDE_COLORS = {BID: BID_COLOR, ASK: ASK_COLOR}  # side name -> semantic color

# Columns: set these to your table's column names
PRICE = "Price (USD)"  # role: price
QUANTITY = "Quantity (BTC)"  # role: quantity
SIDE = "Side"  # role: side

# Data: replace this block with your own table, for example df = pd.read_csv("order_book.csv")
np.random.seed(42)
n_levels = 50
sides = ["Bid"] * n_levels + ["Ask"] * n_levels
prices = np.concatenate([59_994.0 - np.arange(n_levels), 60_006.0 + np.arange(n_levels)])

# Volume grows away from the mid price (deeper liquidity at worse prices)
quantities = np.concatenate(
    [0.05 + np.arange(1, n_levels + 1) * 0.15 + np.random.exponential(0.3, n_levels) for _ in range(2)]
)

# Liquidity walls at specific levels
quantities[15] += 8.0
quantities[30] += 5.0
quantities[n_levels + 12] += 7.5
quantities[n_levels + 28] += 4.0
df = pd.DataFrame({SIDE: sides, PRICE: prices, QUANTITY: quantities})

# Plot: reads only df and the constants above
best_bid = df.loc[df[SIDE] == BID, PRICE].max()
best_ask = df.loc[df[SIDE] == ASK, PRICE].min()
mid_price = (best_bid + best_ask) / 2
spread = best_ask - best_bid

# Step polygons: accumulate from the best price outward, one plateau per price level
steps = {}
for side, rows in df.groupby(SIDE, sort=False):
    rows = rows.assign(dist=(rows[PRICE] - mid_price).abs()).sort_values("dist")
    px = rows[PRICE].to_numpy()
    cum = rows[QUANTITY].cumsum().to_numpy()
    x_poly = np.append(np.repeat(px, 2), px[-1])
    y_poly = np.concatenate([[0.0], np.repeat(cum, 2)[:-1], [0.0]])
    steps[side] = (px, cum, x_poly, y_poly)
max_cum = max(cum[-1] for _, cum, _, _ in steps.values())
x_pad = (df[PRICE].max() - df[PRICE].min()) * 0.05

# Title — scaled for length
title = "BTC/USD Order Book Depth · depth-order-book · python · bokeh · anyplot.ai"
n_chars = len(title)
title_fontsize = f"{max(34, round(50 * 67 / n_chars))}pt"

# Figure
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PRICE,
    y_axis_label="Cumulative Volume (BTC)",
    toolbar_location=None,
    x_range=Range1d(df[PRICE].min() - x_pad, df[PRICE].max() + x_pad),
    y_range=Range1d(0, max_cum * 1.12),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Fill + staircase outline per side, with a direct label in the side's color
for i, (side, (px, cum, x_poly, y_poly)) in enumerate(steps.items()):
    color = SIDE_COLORS.get(side, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)])
    p.patch(x=x_poly, y=y_poly, fill_color=color, fill_alpha=0.25, line_color=None)
    p.line(x=x_poly[:-1], y=y_poly[:-1], line_color=color, line_width=3.5, line_alpha=0.95)
    k = min(int(len(px) * 0.45), len(px) - 1)
    p.add_layout(
        Label(
            x=px[k],
            y=cum[k] + max_cum * 0.05,
            text=f"{side}s",
            text_font_size="42pt",
            text_color=color,
            text_align="center",
            text_font_style="bold",
            background_fill_color=None,
        )
    )

# Spread gap highlight — BoxAnnotation covers the bid-ask spread region
p.add_layout(BoxAnnotation(left=best_bid, right=best_ask, fill_color=INK_MUTED, fill_alpha=0.07, line_color=None))

# Mid price dashed vertical line
p.add_layout(
    Span(
        location=mid_price, dimension="height", line_color=INK_SOFT, line_dash="dashed", line_width=2.5, line_alpha=0.65
    )
)

# Mid price and spread annotations — secondary info uses smaller text for hierarchy
p.add_layout(
    Label(
        x=mid_price + 2.0,
        y=max_cum * 0.88,
        text=f"Mid: ${mid_price:,.0f}",
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="left",
        background_fill_color=None,
    )
)
p.add_layout(
    Label(
        x=mid_price + 2.0,
        y=max_cum * 0.78,
        text=f"Spread: ${spread:.0f}",
        text_font_size="30pt",
        text_color=INK_MUTED,
        text_align="left",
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
