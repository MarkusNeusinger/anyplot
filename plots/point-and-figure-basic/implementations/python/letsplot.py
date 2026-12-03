""" anyplot.ai
point-and-figure-basic: Point and Figure Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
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
    geom_abline,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: X columns take position 1, O columns the red at position 5
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BOX_SIZE = 2.0  # price per box in dollars
REVERSAL = 3  # boxes of reverse movement that start a new column

# Columns: set these to your table's column names
DATE = "Date"  # role: date
HIGH = "High ($)"  # role: high
LOW = "Low ($)"  # role: low
CLOSE = "Close ($)"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_days = 300

returns = np.random.normal(0.001, 0.02, n_days)
returns[50:100] += 0.005  # Uptrend
returns[150:200] -= 0.004  # Downtrend
returns[250:280] += 0.006  # Uptrend

close = 100 * np.cumprod(1 + returns)
df = pd.DataFrame(
    {DATE: pd.bdate_range("2024-01-02", periods=n_days), HIGH: close * 1.005, LOW: close * 0.995, CLOSE: close}
)

# Plot: point and figure construction (3-box reversal) from the closing prices
COLUMN = "Column (Reversal Number)"
PRICE = "Price ($)"
SYMBOL = "Symbol"
DIRECTION = "Direction"

pnf_rows = []
closes = df[CLOSE].dropna()
current_box = int(closes.iloc[0] / BOX_SIZE) * BOX_SIZE
direction = None
column_idx = 0

for price in closes:
    price_box = int(price / BOX_SIZE) * BOX_SIZE

    if direction is None:
        if price_box > current_box:
            direction = "up"
            for b in range(int(current_box / BOX_SIZE), int(price_box / BOX_SIZE) + 1):
                pnf_rows.append((column_idx, b * BOX_SIZE, "X", "up"))
            current_box = price_box
        elif price_box < current_box:
            direction = "down"
            for b in range(int(price_box / BOX_SIZE), int(current_box / BOX_SIZE) + 1):
                pnf_rows.append((column_idx, b * BOX_SIZE, "O", "down"))
            current_box = price_box

    elif direction == "up":
        if price_box > current_box:
            for b in range(int(current_box / BOX_SIZE) + 1, int(price_box / BOX_SIZE) + 1):
                pnf_rows.append((column_idx, b * BOX_SIZE, "X", "up"))
            current_box = price_box
        elif price_box <= current_box - REVERSAL * BOX_SIZE:
            column_idx += 1
            for b in range(int(price_box / BOX_SIZE), int(current_box / BOX_SIZE)):
                pnf_rows.append((column_idx, b * BOX_SIZE, "O", "down"))
            current_box = price_box
            direction = "down"

    elif direction == "down":
        if price_box < current_box:
            for b in range(int(price_box / BOX_SIZE), int(current_box / BOX_SIZE)):
                pnf_rows.append((column_idx, b * BOX_SIZE, "O", "down"))
            current_box = price_box
        elif price_box >= current_box + REVERSAL * BOX_SIZE:
            column_idx += 1
            for b in range(int(current_box / BOX_SIZE) + 1, int(price_box / BOX_SIZE) + 1):
                pnf_rows.append((column_idx, b * BOX_SIZE, "X", "up"))
            current_box = price_box
            direction = "up"

pnf = pd.DataFrame(pnf_rows, columns=[COLUMN, PRICE, SYMBOL, DIRECTION])
pnf = pnf.drop_duplicates(subset=[COLUMN, PRICE])

# 45-degree trend lines: one box per column in chart coordinates
low_row = pnf.loc[pnf[PRICE].idxmin()]
high_row = pnf.loc[pnf[PRICE].idxmax()]
support_intercept = low_row[PRICE] - BOX_SIZE * low_row[COLUMN]  # ascending, slope +box
resistance_intercept = high_row[PRICE] + BOX_SIZE * high_row[COLUMN]  # descending, slope -box

plot = (
    ggplot(pnf, aes(x=COLUMN, y=PRICE, label=SYMBOL, color=DIRECTION))
    + geom_abline(slope=BOX_SIZE, intercept=support_intercept, color=INK_SOFT, linetype="dashed", size=0.8)
    + geom_abline(slope=-BOX_SIZE, intercept=resistance_intercept, color=INK_SOFT, linetype="dashed", size=0.8)
    + geom_text(
        size=5.2,
        fontface="bold",
        tooltips=layer_tooltips().line(f"{COLUMN}: @{{{COLUMN}}}").line(f"{PRICE}: @{{{PRICE}}}"),
    )
    + scale_color_manual(values={"up": IMPRINT_PALETTE[0], "down": IMPRINT_PALETTE[4]})
    + labs(title="point-and-figure-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_position="none",
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.2),
        panel_grid_minor_y=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
