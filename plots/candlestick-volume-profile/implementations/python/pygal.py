""" anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: up days green, down days red (finance semantic exception), profile in blue
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[2]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_SHARE = 0.70  # the value area grows until it holds this share of the volume
PRICE_UNIT = "USD"
PRICE_TITLE = "Lumber (USD/1,000 bd ft)"


def blend(hex_color, share):
    """The colour at `share` of the way from the page to `hex_color`."""
    page = [int(PAGE_BG[i : i + 2], 16) for i in (1, 3, 5)]
    ink = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (c - p) * share):02X}" for p, c in zip(page, ink, strict=True))


# Columns: set these to your table's column names
DATE = "Trading day"  # role: date
OPEN = "Open (USD per 1,000 board feet)"  # role: open
HIGH = "High (USD per 1,000 board feet)"  # role: high
LOW = "Low (USD per 1,000 board feet)"  # role: low
CLOSE = "Close (USD per 1,000 board feet)"  # role: close
VOLUME = "Volume (contracts)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("lumber_daily.csv")
np.random.seed(42)
days = pd.bdate_range("2024-03-04", periods=90)
drift = np.concatenate([np.full(25, 1.1), np.zeros(30), np.full(8, -6.5), np.full(27, 0.35)])
noise = np.random.normal(0, 3.2, 90)
closes = 548 + np.cumsum(drift + noise)
closes[25:55] = 578 + np.random.normal(0, 3.0, 30)  # a sideways stretch around one level
opens = np.concatenate([[546.0], closes[:-1] + np.random.normal(0, 1.2, 89)])
highs = np.maximum(opens, closes) + np.abs(np.random.normal(0, 2.6, 90))
lows = np.minimum(opens, closes) - np.abs(np.random.normal(0, 2.6, 90))
volumes = np.random.gamma(6, 600, 90) * np.where(np.abs(drift) > 3, 2.2, 1.0)
df = pd.DataFrame(
    {
        DATE: days,
        OPEN: opens.round(1),
        HIGH: highs.round(1),
        LOW: lows.round(1),
        CLOSE: closes.round(1),
        VOLUME: volumes.round(),
    }
)

# Plot: volume by price, each day's volume spread evenly from its low to its high
dates = pd.to_datetime(df[DATE])
day_x = (dates - dates.min()).dt.days.to_numpy(dtype=float)
low, high = df[LOW].to_numpy(dtype=float), df[HIGH].to_numpy(dtype=float)
vol = df[VOLUME].to_numpy(dtype=float)
price_lo, price_hi = np.nanmin(low), np.nanmax(high)
edges = np.linspace(price_lo, price_hi, N_BINS + 1)
bin_h = edges[1] - edges[0]
middles = (edges[:-1] + edges[1:]) / 2

span = high - low
overlap = np.clip(np.minimum(high[:, None], edges[None, 1:]) - np.maximum(low[:, None], edges[None, :-1]), 0, None)
spread = np.divide(overlap, span[:, None], out=np.zeros_like(overlap), where=span[:, None] > 0)
flat_bin = np.clip(np.floor((low - price_lo) / bin_h), 0, N_BINS - 1)  # a day with low == high
flat = (span == 0) & np.isfinite(vol)
spread[np.flatnonzero(flat), flat_bin[flat].astype(int)] = 1.0
profile = np.nansum(spread * vol[:, None], axis=0)
total = profile.sum()

# Point of control: the largest bin; a tie goes to the bin nearer the middle of the range, then the lower
top_bins = np.flatnonzero(profile == profile.max())
poc = int(top_bins[np.argmin(np.abs(middles[top_bins] - (price_lo + price_hi) / 2))])

# Value area: grow from the point of control by the larger neighbour until the share is reached
lo_i = hi_i = poc
inside = profile[poc]
while inside < VALUE_AREA_SHARE * total and (lo_i > 0 or hi_i < N_BINS - 1):
    below = profile[lo_i - 1] if lo_i > 0 else -1.0
    above = profile[hi_i + 1] if hi_i < N_BINS - 1 else -1.0
    take_above = above > below or (
        above == below and abs(middles[hi_i + 1] - middles[poc]) <= abs(middles[lo_i - 1] - middles[poc])
    )
    if take_above:
        hi_i += 1
        inside += above
    else:
        lo_i -= 1
        inside += below
va_share = inside / total

# Layout: candles on calendar days, the profile in a strip of its own to their right
x_end = np.nanmax(day_x)
strip_x0 = x_end + 0.05 * x_end
bar_full = 0.42 * strip_x0  # the longest bar takes about 30 % of the plot width
vol_to_x = bar_full / profile.max()
x_max = strip_x0 + bar_full * 1.08
half_body = 0.32 * np.nanmin(np.diff(day_x))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(UP_COLOR, DOWN_COLOR, blend(PROFILE_COLOR, 0.5), blend(PROFILE_COLOR, 0.8), PROFILE_COLOR, INK_SOFT),
    opacity="1",
    opacity_hover="1",
    dot_opacity="0",  # the dots only carry the hover tooltips; the candles and bars are the marks
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    stroke_width=3,
)

# Price ticks on a 1-2-5 step, with the point of control labelled in the margin
raw_step = (price_hi - price_lo) / 8
magnitude = 10 ** math.floor(math.log10(raw_step))
step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
poc_price = middles[poc]
ticks = np.arange(math.ceil(price_lo / step) * step, price_hi + step / 2, step)
y_labels = [{"value": float(t), "label": f"{t:.0f}"} for t in ticks if abs(t - poc_price) > 0.4 * step]
y_labels.append({"value": float(poc_price), "label": f"POC {poc_price:.1f} {PRICE_UNIT}"})

# Date ticks every second week, volume ticks under the profile strip
date_every = max(1, len(df) // 9)
x_labels = [{"value": float(day_x[i]), "label": dates.iloc[i].strftime("%b %d")} for i in range(0, len(df), date_every)]
vol_step = 10 ** math.floor(math.log10(profile.max() / 2))
vol_step *= next(m for m in (1, 2, 5, 10) if m * vol_step >= profile.max() / 3)
x_labels += [
    {"value": float(strip_x0 + v * vol_to_x), "label": f"{v / 1000:.0f}k" if v else "0"}
    for v in np.arange(0, profile.max() + vol_step / 2, vol_step)
]

title = "candlestick-volume-profile · python · pygal · anyplot.ai"
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=f"{DATE}   |   {VOLUME} traded at each price",
    y_title=PRICE_TITLE,
    xrange=(float(np.nanmin(day_x)) - 1.5, float(x_max)),
    range=(float(price_lo - 0.03 * (price_hi - price_lo)), float(price_hi + 0.03 * (price_hi - price_lo))),
    y_labels=y_labels,
    x_labels=x_labels,
    show_dots=False,
    dots_size=10,
    show_x_guides=False,
    show_y_guides=True,
    fill=True,
    allow_interruptions=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=36,
    margin_top=30,
    margin_bottom=70,
    margin_right=60,
    spacing=30,
    truncate_label=-1,
    print_values=False,
    # Axis labels stay silent on hover, so only the data answers the pointer
    css=["file://style.css", "file://graph.css", "inline:.axis { pointer-events: none; }"],
)

# Candles: each a wick from low to high and a body from open to close, drawn as closed paths;
# every corner carries the day's tooltip on an invisible dot, so hovering a candle names its day
up = (df[CLOSE] >= df[OPEN]).to_numpy()
candle_series = {True: [None], False: [None]}
candle_tips = {True: [""], False: [""]}
for d, x, o, h, lw, c, v, is_up in zip(
    dates, day_x, df[OPEN], df[HIGH], df[LOW], df[CLOSE], df[VOLUME], up, strict=True
):
    if not np.isfinite([x, o, h, lw, c]).all():
        continue  # a day with a missing price draws no candle
    candle_series[is_up] += [(x, lw), (x, h), None]
    candle_series[is_up] += [
        (x - half_body, o),
        (x + half_body, o),
        (x + half_body, c),
        (x - half_body, c),
        (x - half_body, o),
        None,
    ]
    tip = f"{d:%a %b %d, %Y}  O {o:.1f}  H {h:.1f}  L {lw:.1f}  C {c:.1f} {PRICE_UNIT}  Vol {v:,.0f}"
    candle_tips[is_up] += [tip] * 9
for is_up, name in ((True, "Up day (close ≥ open)"), (False, "Down day (close < open)")):
    chart.add(
        name,
        candle_series[is_up],
        stroke_style={"width": 4},
        show_dots=True,
        formatter=lambda _, index, tips=candle_tips[is_up]: tips[index],
    )

# Profile bars: one rectangle per bin, starting at the common zero edge of the strip
groups = {"out": [None], "va": [None], "poc": [None]}
bar_tips = {"out": [""], "va": [""], "poc": [""]}
for i in range(N_BINS):
    if profile[i] <= 0:
        continue
    key = "poc" if i == poc else ("va" if lo_i <= i <= hi_i else "out")
    x1 = strip_x0 + profile[i] * vol_to_x
    y0, y1 = edges[i] + 0.06 * bin_h, edges[i + 1] - 0.06 * bin_h
    groups[key] += [(strip_x0, y0), (x1, y0), (x1, y1), (strip_x0, y1), (strip_x0, y0), None]
    tip = f"{edges[i]:.1f}–{edges[i + 1]:.1f} {PRICE_UNIT}: {profile[i]:,.0f} contracts ({profile[i] / total:.1%})"
    bar_tips[key] += [tip] * 6
for key, name in (
    ("out", "Outside the value area"),
    ("va", f"Value area: {va_share * 100:.1f} % of volume"),
    ("poc", f"Point of control ({profile[poc] / 1000:.1f}k)"),
):
    chart.add(
        name,
        groups[key],
        stroke_style={"width": 1},
        show_dots=True,
        formatter=lambda _, index, tips=bar_tips[key]: tips[index],
    )

# POC line at the middle of its bin, running across the candles to the profile
chart.add(
    f"POC line {poc_price:.1f} {PRICE_UNIT}",
    [(float(np.nanmin(day_x)) - 1.5, poc_price), (strip_x0 + profile[poc] * vol_to_x, poc_price)],
    fill=False,
    stroke_style={"width": 4, "dasharray": "18, 12"},
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
