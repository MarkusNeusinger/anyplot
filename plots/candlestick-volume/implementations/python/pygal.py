"""anyplot.ai
candlestick-volume: Stock Candlestick Chart with Volume
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import sys

import numpy as np
import pandas as pd


# This directory holds a pygal.py next to the real package: drop it from the import path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != current_dir]

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 = up candles, position 5 = down candles
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]


def nice_step(span, max_count):
    """Smallest 1-2-2.5-5 step (times a power of ten) that puts at most max_count steps in span."""
    raw = span / max_count
    magnitude = 10 ** np.floor(np.log10(raw))
    return next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw)


# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("ohlcv.csv")
rng = np.random.default_rng(42)
n_periods = 60
opens, closes = [], []
previous_close = 101.0
for _ in range(n_periods):
    # each day opens within 0.4 USD of the previous close; a pull toward 102 keeps prices in range
    open_price = previous_close + rng.uniform(-0.4, 0.4)
    direction = 1 if rng.random() < 0.5 + 0.09 * (102.0 - open_price) else -1
    previous_close = open_price + direction * rng.uniform(0.3, 2.0)
    opens.append(open_price)
    closes.append(previous_close)
open_prices, close_prices = np.array(opens), np.array(closes)
high_prices = np.maximum(open_prices, close_prices) + rng.uniform(0.1, 1.2, n_periods)
low_prices = np.minimum(open_prices, close_prices) - rng.uniform(0.1, 1.2, n_periods)
df = pd.DataFrame(
    {
        DATE: pd.bdate_range("2024-01-02", periods=n_periods),
        OPEN: open_prices,
        HIGH: high_prices,
        LOW: low_prices,
        CLOSE: close_prices,
        VOLUME: rng.uniform(1e6, 4e6, n_periods),
    }
)


# Plot: pygal has one coordinate system, so both panes share one y axis. The price pane takes the
# upper 70 % of its range, the volume pane the lower 25 %, and custom tick labels name each pane.
PRICE_SHARE, VOLUME_SHARE = 0.70, 0.25
PLOT_W, PLOT_H = 2800, 1400  # approximate pixel size of the plotting area
x = np.arange(len(df), dtype=float)
is_up = (df[CLOSE] >= df[OPEN]).to_numpy()

price_lo = df[LOW].min() - 1.0
price_hi = df[HIGH].max() + 1.0
total = (price_hi - price_lo) / PRICE_SHARE
y_min = price_hi - total
vol_base = y_min
vol_scale = VOLUME_SHARE * total / df[VOLUME].max()
px_per_unit = PLOT_H / total

# Bodies take 60 % of a day's slot, so neighbours never touch at any number of days
body_w = float(np.clip(0.6 * PLOT_W / (len(df) + 1), 4, 70))
wick_w = max(3.0, round(body_w / 6, 1))
widths = (wick_w, body_w, body_w)

body_lo = np.minimum(df[OPEN], df[CLOSE]).to_numpy()
body_hi = np.maximum(df[OPEN], df[CLOSE]).to_numpy()
vol_top = vol_base + df[VOLUME].to_numpy() * vol_scale

# Axis labels: prices in the upper pane, volumes in the lower pane
price_step = nice_step(price_hi - price_lo, 9.5)
price_ticks = np.arange(np.ceil(price_lo / price_step) * price_step, price_hi, price_step)
decimals = next(d for d in range(6) if abs(price_step * 10**d - round(price_step * 10**d)) < 1e-9)
vol_step = nice_step(df[VOLUME].max(), 3)
vol_ticks = np.arange(0, df[VOLUME].max() + 1, vol_step)
y_labels = [{"value": float(v * vol_scale + vol_base), "label": f"{v / 1e6:g}M"} for v in vol_ticks] + [
    {"value": float(p), "label": f"{p:,.{decimals}f}"} for p in price_ticks
]

date_labels = df[DATE].dt.strftime("%b %d").tolist()

# Every candle is three series (wick, body, volume bar) in the color of its direction; a row with a
# missing number leaves out the parts that need it
parts = []
for i in range(len(df)):
    row = df.iloc[i]
    color = UP_COLOR if is_up[i] else DOWN_COLOR
    has_prices = bool(np.isfinite(row[[OPEN, HIGH, LOW, CLOSE]].to_numpy(dtype=float)).all())
    has_volume = bool(np.isfinite(row[VOLUME]))
    text = f"{row[DATE]:%Y-%m-%d}"
    if has_prices:
        text += f"  O {row[OPEN]:.2f}  H {row[HIGH]:.2f}  L {row[LOW]:.2f}  C {row[CLOSE]:.2f}"
    if has_volume:
        text += f"  Vol {row[VOLUME] / 1e6:.2f}M"
    if has_prices:
        parts.append((i, row[LOW], row[HIGH], widths[0], color, text))
        parts.append((i, body_lo[i], body_hi[i], widths[1], color, text))
    if has_volume:
        parts.append((i, vol_base, vol_top[i], widths[2], color, text))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(part[4] for part in parts),
    title_font_size=52,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=40,
    value_font_size=30,
    tooltip_font_size=34,
    stroke_width="inherit",
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="2,8",
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title="Quorvane Stock OHLC with Volume · candlestick-volume · python · pygal · anyplot.ai",
    x_title=f"{DATE}  ·  green: close at or above open, red: close below open",
    y_title="Volume (shares)  ·  Price (USD)",
    show_legend=False,
    show_y_guides=True,
    show_x_guides=False,
    range=(float(y_min), float(price_hi)),
    xrange=(-1.0, float(len(df))),
    y_labels=y_labels,
    x_labels=[float(i) for i in x[::10]],
    x_value_formatter=lambda i: date_labels[int(round(i))],
    include_x_axis=False,
    dots_size=0,
    margin_top=30,
    margin_bottom=20,
    margin_left=30,
    margin_right=60,
    truncate_legend=-1,
    stroke_style={"linecap": "butt"},
)

# One series per wick, body and volume bar: pygal joins the points of a series, so a candle cannot
# share a series with its neighbours. Invisible dots along each mark carry the hover box.
for i, lo, hi, width, _, text in parts:
    dot_count = int(np.clip(np.ceil((hi - lo) * px_per_unit / max(width, 8)) + 1, 2, 40))
    points = [
        {
            "value": (float(x[i]), float(y)),
            "label": text,
            "formatter": lambda _: "",
            "node": {"r": max(width, 8) / 2, "opacity": 0},
        }
        for y in np.linspace(lo, hi, dot_count)
    ]
    chart.add("", points, stroke_style={"width": width}, show_dots=True)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
