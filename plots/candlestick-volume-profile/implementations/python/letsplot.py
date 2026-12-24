""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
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
    geom_hline,
    geom_rect,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    ggtitle,
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_alpha_manual,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_x_datetime,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: up days green, down days red (finance semantic exception), the profile blue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[2]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_TARGET = 0.70  # the value area stops at the first range holding this share
PRICE_UNIT = "USD"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("ohlcv.csv")
# An invented record-label share: a rally, a sideways stretch, a sharp drop after a
# catalogue-sale rumour, then a partial recovery
np.random.seed(42)
days = pd.bdate_range("2024-09-02", periods=90)
drift = np.concatenate([np.full(25, 0.32), np.full(33, 0.0), np.full(10, -0.95), np.full(22, 0.17)])
noise = np.random.normal(0, 0.55, len(days))
closes = 42.0 + np.cumsum(drift + noise)
opens = np.concatenate([[41.8], closes[:-1]]) + np.random.normal(0, 0.18, len(days))
spread = np.abs(np.random.normal(0.55, 0.25, len(days))) + 0.15
highs = np.maximum(opens, closes) + spread * np.random.uniform(0.3, 1.0, len(days))
lows = np.minimum(opens, closes) - spread * np.random.uniform(0.3, 1.0, len(days))
volume_boost = np.where((np.arange(len(days)) >= 58) & (np.arange(len(days)) < 68), 2.4, 1.0)
volumes = np.random.lognormal(np.log(1.6e6), 0.28, len(days)) * volume_boost
df = pd.DataFrame(
    {
        DATE: days,
        OPEN: opens.round(2),
        HIGH: highs.round(2),
        LOW: lows.round(2),
        CLOSE: closes.round(2),
        VOLUME: volumes.round(-3),
    }
)

# Plot: reads only df and the constants above
candles = df.dropna(subset=[OPEN, HIGH, LOW, CLOSE]).copy()
candles["Day"] = np.where(candles[CLOSE] >= candles[OPEN], "Up (close ≥ open)", "Down (close < open)")
candles["Body low"] = candles[[OPEN, CLOSE]].min(axis=1)
candles["Body high"] = candles[[OPEN, CLOSE]].max(axis=1)
half_day = candles[DATE].diff().median() * 0.34
candles["Left"] = candles[DATE] - half_day
candles["Right"] = candles[DATE] + half_day

# Volume profile: each day's volume spread evenly from its low to its high, split by overlap
price_lo = candles[LOW].min()
price_hi = candles[HIGH].max()
edges = np.linspace(price_lo, price_hi, N_BINS + 1)
bin_volume = np.zeros(N_BINS)
for low, high, vol in candles[[LOW, HIGH, VOLUME]].itertuples(index=False):
    if not np.isfinite(vol):
        continue
    if high > low:
        overlap = np.clip(np.minimum(edges[1:], high) - np.maximum(edges[:-1], low), 0, None)
        bin_volume += vol * overlap / (high - low)
    else:
        bin_volume[min(np.searchsorted(edges, low, side="right") - 1, N_BINS - 1)] += vol
mids = (edges[:-1] + edges[1:]) / 2
total_volume = bin_volume.sum()

# Point of control: largest bin; ties go to the middle nearest the range centre, then the lower bin
top_bins = np.flatnonzero(bin_volume == bin_volume.max())
poc = int(min(top_bins, key=lambda b: (abs(mids[b] - (price_lo + price_hi) / 2), b)))

# Value area: grow one unbroken range from the POC, adding the larger neighbour each step
va_lo, va_hi = poc, poc
while bin_volume[va_lo : va_hi + 1].sum() < VALUE_AREA_TARGET * total_volume:
    below = bin_volume[va_lo - 1] if va_lo > 0 else -1.0
    above = bin_volume[va_hi + 1] if va_hi < N_BINS - 1 else -1.0
    if below > above or (below == above and abs(mids[va_lo - 1] - mids[poc]) < abs(mids[va_hi + 1] - mids[poc])):
        va_lo -= 1
    else:
        va_hi += 1
va_share = bin_volume[va_lo : va_hi + 1].sum() / total_volume

va_label = f"Value area ({va_share * 100:.1f} % of volume)"
zone = np.where((np.arange(N_BINS) >= va_lo) & (np.arange(N_BINS) <= va_hi), va_label, "Outside value area")
zone[poc] = "Point of control"
profile = pd.DataFrame(
    {
        "Bin low": edges[:-1],
        "Bin high": edges[1:],
        "Price bin (USD)": [f"{lo:.2f} – {hi:.2f}" for lo, hi in zip(edges[:-1], edges[1:], strict=True)],
        "Volume (million shares)": (bin_volume / 1e6).round(2),
        "Profile": zone,
        "Zero": 0.0,
    }
)
profile = profile[profile["Volume (million shares)"] > 0]
poc_price = mids[poc]
poc_volume = bin_volume[poc] / 1e6
price_limits = [price_lo - (price_hi - price_lo) * 0.03, price_hi + (price_hi - price_lo) * 0.03]

# Style
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_blank(),
    panel_grid_major_y=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_blank(),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
)

candle_plot = (
    ggplot(candles)
    + geom_hline(yintercept=poc_price, color=INK_SOFT, size=0.7, linetype="dashed", tooltips="none")
    + geom_segment(aes(x=DATE, xend=DATE, y=LOW, yend=HIGH, color="Day"), size=0.6, show_legend=False, tooltips="none")
    + geom_rect(
        aes(xmin="Left", xmax="Right", ymin="Body low", ymax="Body high", fill="Day", color="Day"),
        size=0.4,
        tooltips=layer_tooltips()
        .line(f"@|@{{{OPEN}}}")
        .line(f"@|@{{{HIGH}}}")
        .line(f"@|@{{{LOW}}}")
        .line(f"@|@{{{CLOSE}}}")
        .line(f"@|@{{{VOLUME}}}"),
    )
    + scale_fill_manual(values=[UP_COLOR, DOWN_COLOR], breaks=["Up (close ≥ open)", "Down (close < open)"])
    + scale_color_manual(values=[UP_COLOR, DOWN_COLOR], breaks=["Up (close ≥ open)", "Down (close < open)"])
    + guides(color="none")
    + scale_x_datetime(format="%b %d", expand=[0.01, 0])
    + scale_y_continuous(limits=price_limits, expand=[0, 0])
    + labs(x=DATE, y=f"Share price ({PRICE_UNIT})")
    + anyplot_theme
    + theme(legend_position=[0.02, 0.03], legend_justification=[0, 0])
)

profile_plot = (
    ggplot(profile)
    + geom_rect(
        aes(xmin="Zero", xmax="Volume (million shares)", ymin="Bin low", ymax="Bin high", alpha="Profile"),
        fill=PROFILE_COLOR,
        color=PAGE_BG,
        size=0.4,
        tooltips=layer_tooltips().line("@|@{Price bin (USD)}").line("@|@{Volume (million shares)}"),
    )
    + geom_rect(
        xmin=0,
        xmax=poc_volume,
        ymin=edges[poc],
        ymax=edges[poc + 1],
        fill="rgba(0,0,0,0)",
        color=INK,
        size=0.9,
        tooltips="none",
    )
    + geom_text(
        x=poc_volume,
        y=poc_price,
        label=f"  POC {poc_price:.2f} {PRICE_UNIT}",
        hjust=0,
        color=INK,
        size=5.5,
        fontface="bold",
    )
    + scale_alpha_manual(values=[1.0, 0.75, 0.4], breaks=["Point of control", va_label, "Outside value area"])
    + guides(alpha=guide_legend(ncol=1))
    + scale_x_continuous(limits=[0, poc_volume * 1.65], expand=[0, 0])
    + scale_y_continuous(limits=price_limits, expand=[0, 0])
    + labs(x="Volume (million shares)", y="")
    + anyplot_theme
    + theme(
        axis_text_y=element_blank(),
        axis_line_y=element_blank(),
        legend_position=[0.98, 0.42],
        legend_justification=[1, 0.5],
    )
)

title = "Sonora Music Group Shares · candlestick-volume-profile · python · letsplot · anyplot.ai"
plot = (
    gggrid([candle_plot, profile_plot], ncol=2, widths=[2.5, 1.5], align=True)
    + ggsize(800, 450)
    + ggtitle(title)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=round(16 * min(1.0, 67 / len(title)))),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
