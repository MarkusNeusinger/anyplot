""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_manual,
    scale_color_manual,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: up days green, down days matte red (loss), the profile in blue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[2]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_TARGET = 0.70  # share of the volume the value area grows to
PROFILE_WIDTH = 0.30  # the longest bar takes this share of the plot width
PRICE_UNIT = "USD/t"
VOLUME_UNIT = "lots"
UP_LABEL = "Up (close ≥ open)"
DOWN_LABEL = "Down (close < open)"

# Columns: set these to your table's column names
DATE = "Trading day"  # role: date
OPEN = "Open (USD/t)"  # role: open
HIGH = "High (USD/t)"  # role: high
LOW = "Low (USD/t)"  # role: low
CLOSE = "Close (USD/t)"  # role: close
VOLUME = "Volume (lots)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("copper_contract.csv")
# An invented copper cathode futures contract over one quarter of trading days
np.random.seed(42)
dates = pd.bdate_range("2024-07-01", periods=90)
drift = np.concatenate(
    [
        np.full(28, 14.0),  # steady climb on restocking demand
        np.full(34, 0.0),  # sideways while smelters and fabricators settle on a price
        np.full(7, -68.0),  # sharp sell-off after a weak factory-orders report
        np.full(21, 9.0),  # partial recovery
    ]
)
noise_scale = np.concatenate([np.full(28, 38.0), np.full(34, 30.0), np.full(7, 45.0), np.full(21, 36.0)])
closes = 8420 + np.cumsum(drift + np.random.normal(0, 1, 90) * noise_scale)
opens = np.concatenate([[8405.0], closes[:-1] + np.random.normal(0, 12, 89)])
body_top = np.maximum(opens, closes)
body_bottom = np.minimum(opens, closes)
highs = body_top + np.abs(np.random.normal(0, 24, 90)) + 6
lows = body_bottom - np.abs(np.random.normal(0, 24, 90)) - 6
volume_base = np.concatenate([np.full(28, 7200.0), np.full(34, 9800.0), np.full(7, 15500.0), np.full(21, 6800.0)])
volumes = np.round(volume_base * np.random.lognormal(0, 0.22, 90), -1)
df = pd.DataFrame(
    {
        DATE: dates,
        OPEN: opens.round(1),
        HIGH: highs.round(1),
        LOW: lows.round(1),
        CLOSE: closes.round(1),
        VOLUME: volumes,
    }
)

# Plot: reads only df and the constants above
candles = df.dropna(subset=[DATE, OPEN, HIGH, LOW, CLOSE]).copy()
candles[DATE] = pd.to_datetime(candles[DATE])
candles["direction"] = np.where(candles[CLOSE] >= candles[OPEN], UP_LABEL, DOWN_LABEL)
candles["body_low"] = candles[[OPEN, CLOSE]].min(axis=1)
candles["body_high"] = candles[[OPEN, CLOSE]].max(axis=1)
spacing = candles[DATE].sort_values().diff().median()
candles["x_left"] = candles[DATE] - spacing * 0.32
candles["x_right"] = candles[DATE] + spacing * 0.32

# Volume by price: each day's volume spread evenly from its low to its high
edges = np.linspace(candles[LOW].min(), candles[HIGH].max(), N_BINS + 1)
bin_volume = np.zeros(N_BINS)
for low, high, vol in candles[[LOW, HIGH, VOLUME]].itertuples(index=False):
    if pd.isna(vol):
        continue
    if high > low:
        overlap = np.clip(np.minimum(edges[1:], high) - np.maximum(edges[:-1], low), 0, None)
        bin_volume += vol * overlap / (high - low)
    else:
        bin_volume[min(np.searchsorted(edges, low, side="right") - 1, N_BINS - 1)] += vol
total_volume = bin_volume.sum()
mids = (edges[:-1] + edges[1:]) / 2

# Point of control: the largest bin; a tie goes to the bin nearest the range middle, then the lower
tied = np.flatnonzero(bin_volume == bin_volume.max())
poc = int(tied[np.argmin(np.abs(mids[tied] - (edges[0] + edges[-1]) / 2))])

# Value area: grow from the POC towards the larger neighbour until it holds the target share
va_low, va_high = poc, poc
va_volume = bin_volume[poc]
while va_volume < VALUE_AREA_TARGET * total_volume and (va_low > 0 or va_high < N_BINS - 1):
    below = bin_volume[va_low - 1] if va_low > 0 else -1.0
    above = bin_volume[va_high + 1] if va_high < N_BINS - 1 else -1.0
    # on equal volume the bin nearer the POC wins, and on equal distance the one above
    if above > below or (above == below and va_high + 1 - poc <= poc - (va_low - 1)):
        va_high += 1
        va_volume += bin_volume[va_high]
    else:
        va_low -= 1
        va_volume += bin_volume[va_low]
va_share = va_volume / total_volume

poc_label = "Point of control"
va_label = f"Value area ({va_share * 100:.1f} % of volume)"
outside_label = "Outside value area"
zone = np.where((np.arange(N_BINS) >= va_low) & (np.arange(N_BINS) <= va_high), va_label, outside_label)
zone[poc] = poc_label

# Profile bars start at a common zero edge on the left and lie behind the candles
first_day, last_day = candles[DATE].min(), candles[DATE].max()
zero_edge = first_day - spacing * 1.5
right_edge = last_day + spacing * 3
full_width = right_edge - zero_edge
profile = pd.DataFrame(
    {
        "ymin": edges[:-1],
        "ymax": edges[1:],
        "volume": bin_volume,
        "zone": zone,
        "xmin": zero_edge,
        "xmax": zero_edge + full_width * PROFILE_WIDTH * (bin_volume / bin_volume.max()),
    }
)
profile = profile[profile["volume"] > 0]

poc_price = mids[poc]
poc_text = f"POC {poc_price:,.0f} {PRICE_UNIT} · {bin_volume[poc]:,.0f} {VOLUME_UNIT}"
bin_step = edges[1] - edges[0]
title = "Copper Cathode Contract · candlestick-volume-profile · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot()
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", alpha="zone"),
        data=profile,
        fill=PROFILE_COLOR,
        color=PAGE_BG,
        size=0.25,
    )
    + geom_segment(
        aes(x=DATE, xend=DATE, y=LOW, yend=HIGH, color="direction"), data=candles, size=0.45, show_legend=False
    )
    + geom_rect(
        aes(xmin="x_left", xmax="x_right", ymin="body_low", ymax="body_high", fill="direction", color="direction"),
        data=candles,
        size=0.45,
    )
    + annotate(
        "segment", x=zero_edge, xend=right_edge, y=poc_price, yend=poc_price, color=INK, size=0.5, linetype="dashed"
    )
    + annotate(
        "text",
        x=right_edge,
        y=poc_price + bin_step * 0.4,
        label=poc_text,
        ha="right",
        va="bottom",
        size=8,
        color=INK,
        fontweight="bold",
    )
    + scale_fill_manual(
        values={UP_LABEL: PAGE_BG, DOWN_LABEL: DOWN_COLOR}, limits=[UP_LABEL, DOWN_LABEL], name="Candles"
    )
    + scale_color_manual(
        values={UP_LABEL: UP_COLOR, DOWN_LABEL: DOWN_COLOR}, limits=[UP_LABEL, DOWN_LABEL], name="Candles"
    )
    + scale_alpha_manual(
        values={poc_label: 1.0, va_label: 0.6, outside_label: 0.3},
        limits=[poc_label, va_label, outside_label],
        name=f"Volume by price, {bin_step:,.0f} {PRICE_UNIT} bins",
    )
    + guides(
        alpha=guide_legend(order=2, override_aes={"fill": PROFILE_COLOR, "color": PAGE_BG}),
        fill=guide_legend(order=1),
        color=guide_legend(order=1),
    )
    + scale_x_datetime(date_labels="%b %d", date_breaks="2 weeks", expand=(0, 0), limits=(zero_edge, right_edge))
    + scale_y_continuous(breaks=breaks_extended(n=8), labels=lambda v: [f"{x:,.0f}" for x in v])
    + labs(title=title, x=DATE, y=f"Copper price ({PRICE_UNIT})")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.08),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK),
        legend_position="right",
        legend_box="vertical",
        legend_box_spacing=0.0,
        legend_key_size=12,
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
