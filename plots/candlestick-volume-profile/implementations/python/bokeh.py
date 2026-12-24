""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    ColumnDataSource,
    FixedTicker,
    HoverTool,
    Legend,
    LinearAxis,
    NumeralTickFormatter,
    Range1d,
    Span,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: up days green, down days red (finance semantics), the profile in lavender
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[1]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_TARGET = 0.70  # share of the volume the value area holds
PROFILE_SHARE = 0.28  # share of the plot width the longest bar takes
PROFILE_ROOM = 0.5  # room right of the last candle, as a share of the date span, so bars sit clear of candles
PRICE_UNIT = "USD"
PRICE_AXIS = f"Share price ({PRICE_UNIT})"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("halocline_daily.csv")
np.random.seed(42)
days = pd.bdate_range("2024-03-04", periods=90)
drift = np.concatenate([np.full(30, 0.22), np.full(35, 0.0), np.full(8, 0.85), np.full(17, -0.05)])
noise = np.concatenate([np.full(30, 0.45), np.full(35, 0.35), np.full(8, 0.6), np.full(17, 0.4)])
close = 38.0 + np.cumsum(drift + np.random.normal(0, 1, 90) * noise)
open_ = np.concatenate([[37.8], close[:-1] + np.random.normal(0, 0.15, 89)])
high = np.maximum(open_, close) + np.abs(np.random.normal(0, 0.35, 90))
low = np.minimum(open_, close) - np.abs(np.random.normal(0, 0.35, 90))
volume = np.random.lognormal(np.log(1.3e6), 0.25, 90) * np.where(np.arange(90) >= 65, 1.9, 1.0)
df = pd.DataFrame(
    {
        DATE: days,
        OPEN: open_.round(2),
        HIGH: high.round(2),
        LOW: low.round(2),
        CLOSE: close.round(2),
        VOLUME: volume.round(-3),
    }
)

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
price_low = float(df[LOW].min())
price_high = float(df[HIGH].max())
edges = np.linspace(price_low, price_high, N_BINS + 1)
bin_height = edges[1] - edges[0]
mids = (edges[:-1] + edges[1:]) / 2

# Volume by price: each day's volume spread evenly over its low-high range, split by overlap
valid = df[[LOW, HIGH, VOLUME]].dropna()
lows = valid[LOW].to_numpy(float)[:, None]
highs = valid[HIGH].to_numpy(float)[:, None]
vols = valid[VOLUME].to_numpy(float)[:, None]
span = highs - lows
overlap = np.clip(np.minimum(highs, edges[1:]) - np.maximum(lows, edges[:-1]), 0, None)
spread = np.divide(overlap, span, out=np.zeros_like(overlap), where=span > 0)
point_bin = np.clip(np.floor((lows - price_low) / bin_height), 0, N_BINS - 1).astype(int)
flat = (span == 0) & (np.arange(N_BINS) == point_bin)
profile = ((spread + flat) * vols).sum(axis=0)
total_volume = profile.sum()

# Point of control: the largest bin; a tie goes to the bin nearer the middle of the range, then the lower one
range_mid = (price_low + price_high) / 2
poc = min(np.flatnonzero(profile == profile.max()), key=lambda i: (abs(mids[i] - range_mid), i))

# Value area: grow from the POC by the larger neighbour until the target share is reached
lo_bin, hi_bin = poc, poc
while profile[lo_bin : hi_bin + 1].sum() < VALUE_AREA_TARGET * total_volume:
    below = profile[lo_bin - 1] if lo_bin > 0 else -1.0
    above = profile[hi_bin + 1] if hi_bin < N_BINS - 1 else -1.0
    if above >= below:
        hi_bin += 1
    else:
        lo_bin -= 1
va_share = profile[lo_bin : hi_bin + 1].sum() / total_volume
bins = pd.DataFrame({"mid": mids, "volume": profile, "low": edges[:-1], "high": edges[1:]})
bins["zone"] = np.where((bins.index >= lo_bin) & (bins.index <= hi_bin), "value", "outside")
bins.loc[poc, "zone"] = "poc"

# Candles
candles = df.assign(
    body_top=df[[OPEN, CLOSE]].max(axis=1),
    body_bottom=df[[OPEN, CLOSE]].min(axis=1),
    color=np.where(df[CLOSE] >= df[OPEN], UP_COLOR, DOWN_COLOR),
)
candles[DATE] = dates
candle_width = dates.diff().min() * 0.7

price_pad = (price_high - price_low) * 0.04
title = "Halocline Ocean Analytics · candlestick-volume-profile · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_type="datetime",
    x_range=Range1d(dates.min() - candle_width, dates.max() + (dates.max() - dates.min()) * PROFILE_ROOM),
    x_axis_label=DATE,
    y_axis_label=PRICE_AXIS,
    y_range=Range1d(price_low - price_pad, price_high + price_pad),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=360,
)

# Profile behind the candles: a reversed volume range anchors every bar at the right edge
max_volume = profile.max()
p.extra_x_ranges = {"volume": Range1d(start=max_volume / PROFILE_SHARE, end=0)}
legend_items = []
for zone, alpha, outline, label in [
    ("outside", 0.22, None, "Outside value area"),
    ("value", 0.5, None, f"Value area ({va_share:.1%} of volume)".replace("%", " %")),
    ("poc", 0.85, INK, "Point of control"),
]:
    bars = p.hbar(
        y="mid",
        height=bin_height * 0.92,
        left=0,
        right="volume",
        x_range_name="volume",
        source=ColumnDataSource(bins[bins["zone"] == zone]),
        fill_color=PROFILE_COLOR,
        fill_alpha=alpha,
        line_color=outline,
        line_width=3,
    )
    legend_items.append((label, [bars]))
p.add_tools(
    HoverTool(
        renderers=[item[1][0] for item in legend_items],
        tooltips=[("Price bin", "@low{0.00} – @high{0.00}"), ("Volume", "@volume{0.00 a}")],
    )
)

# Volume scale above the plot, ticked only over the profile's own length
magnitude = 10 ** np.floor(np.log10(max_volume))
step = next(m * magnitude for m in (0.2, 0.5, 1, 2, 5) if max_volume / (m * magnitude) <= 4)
volume_axis = LinearAxis(
    x_range_name="volume",
    axis_label=VOLUME,
    ticker=FixedTicker(ticks=list(np.arange(0, max_volume + step / 2, step))),
    formatter=NumeralTickFormatter(format="0.[0]a"),
)
p.add_layout(volume_axis, "above")

# POC line across the candles, labeled in the right margin
poc_price = mids[poc]
p.add_layout(Span(location=poc_price, dimension="width", line_color=INK, line_width=3, line_dash="dashed"))
poc_axis = LinearAxis(
    ticker=FixedTicker(ticks=[poc_price]), major_label_overrides={poc_price: f"POC {poc_price:.2f} {PRICE_UNIT}"}
)
p.add_layout(poc_axis, "right")

source = ColumnDataSource(candles)
p.segment(x0=DATE, y0=LOW, x1=DATE, y1=HIGH, source=source, line_color="color", line_width=4)
up_rows = ColumnDataSource(candles[candles[CLOSE] >= candles[OPEN]])
down_rows = ColumnDataSource(candles[candles[CLOSE] < candles[OPEN]])
for position, (rows, color, label) in enumerate([(up_rows, UP_COLOR, "Up day"), (down_rows, DOWN_COLOR, "Down day")]):
    bodies = p.vbar(
        x=DATE,
        width=candle_width,
        top="body_top",
        bottom="body_bottom",
        source=rows,
        fill_color=color,
        line_color=color,
        line_width=3,
    )
    legend_items.insert(position, (label, [bodies]))
    p.add_tools(
        HoverTool(
            renderers=[bodies],
            formatters={f"@{{{DATE}}}": "datetime"},
            tooltips=[
                (DATE, f"@{{{DATE}}}{{%F}}"),
                (OPEN, f"@{{{OPEN}}}{{0.00}}"),
                (HIGH, f"@{{{HIGH}}}{{0.00}}"),
                (LOW, f"@{{{LOW}}}{{0.00}}"),
                (CLOSE, f"@{{{CLOSE}}}{{0.00}}"),
                (VOLUME, f"@{{{VOLUME}}}{{0.00 a}}"),
            ],
        )
    )

legend = Legend(items=legend_items, location="top_left")
p.add_layout(legend)

# Style
p.title.text_font_size = f"{max(34, round(50 * 67 / len(title)))}pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
for axis in [p.below[0], p.left[0], volume_axis]:
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
volume_axis.axis_line_color = None
poc_axis.major_label_text_font_size = "34pt"
poc_axis.major_label_text_font_style = "bold"
poc_axis.major_label_text_color = INK
poc_axis.axis_line_color = None
poc_axis.major_tick_line_color = None
poc_axis.minor_tick_line_color = None
month_starts = pd.date_range(dates.min(), dates.max(), freq="MS")
p.below[0].ticker = FixedTicker(ticks=[t.timestamp() * 1000 for t in month_starts])
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.9
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

# Save
output_file(f"plot-{THEME}.html")
save(p)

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
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
