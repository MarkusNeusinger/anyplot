""" anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import os
import re
import sys
from datetime import datetime, timedelta


# Script is named pygal.py — remove its directory from sys.path so the real package resolves
sys.path = [p for p in sys.path if p != os.path.dirname(os.path.abspath(__file__))]

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (chrome adapts, data colors do not)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic exception: green up / red down is the universal candlestick convention
BULL_CLR = IMPRINT_PALETTE[0]
BEAR_CLR = IMPRINT_PALETTE[4]
TENKAN_CLR = IMPRINT_PALETTE[1]
KIJUN_CLR = IMPRINT_PALETTE[2]
SPAN_A_CLR = IMPRINT_PALETTE[7]
SPAN_B_CLR = IMPRINT_PALETTE[3]
CHIKOU_CLR = IMPRINT_PALETTE[5]
CLOUD_OPA = "0.25" if THEME == "light" else "0.22"

# Constants: standard Ichimoku parameters and the window the chart shows
TENKAN_P, KIJUN_P, SENKOU_B_P, SHIFT = 9, 26, 52, 26
VIEW_N = 120  # candles shown; the cloud runs SHIFT periods beyond the last one

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open ($)"  # role: open
HIGH = "High ($)"  # role: high
LOW = "Low ($)"  # role: low
CLOSE = "Close ($)"  # role: close
TENKAN = "Tenkan-sen"  # role: tenkan_sen
KIJUN = "Kijun-sen"  # role: kijun_sen
SPAN_A = "Senkou Span A"  # role: senkou_span_a
SPAN_B = "Senkou Span B"  # role: senkou_span_b
CHIKOU = "Chikou Span"  # role: chikou_span

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# Each indicator sits on the row it is computed on; the plot code applies the +/- 26 shift.
np.random.seed(42)
n_days = 180
trading_days = []
cur = datetime(2024, 1, 2)
for _ in range(n_days):
    while cur.weekday() >= 5:
        cur += timedelta(days=1)
    trading_days.append(cur)
    cur += timedelta(days=1)

closes = 175.0 * np.cumprod(1 + np.random.randn(n_days) * 1.8 / 100)
opens, highs, lows = [], [], []
for i, close in enumerate(closes):
    intraday_range = close * (abs(np.random.randn()) * 1.5 + 0.3) / 100
    open_price = 175.0 if i == 0 else closes[i - 1]
    opens.append(open_price)
    highs.append(max(open_price, close) + np.random.rand() * intraday_range)
    lows.append(min(open_price, close) - np.random.rand() * intraday_range)

df = pd.DataFrame({DATE: trading_days, OPEN: opens, HIGH: highs, LOW: lows, CLOSE: closes})
tenkan = (df[HIGH].rolling(TENKAN_P).max() + df[LOW].rolling(TENKAN_P).min()) / 2
kijun = (df[HIGH].rolling(KIJUN_P).max() + df[LOW].rolling(KIJUN_P).min()) / 2
df[TENKAN] = tenkan
df[KIJUN] = kijun
df[SPAN_A] = (tenkan + kijun) / 2
df[SPAN_B] = (df[HIGH].rolling(SENKOU_B_P).max() + df[LOW].rolling(SENKOU_B_P).min()) / 2
df[CHIKOU] = df[CLOSE]

# Plot: reads only df and the constants above
n = len(df)
view_start = max(0, n - VIEW_N)
total_x = n - view_start + SHIFT
dates = df[DATE].tolist()
date_map = {i - view_start + 1: dates[i] for i in range(view_start, n)}

# Candlestick segments: wicks and bodies split by direction
bull_wicks, bear_wicks, bull_bodies, bear_bodies = [], [], [], []
for i in range(view_start, n):
    o, h, lo, c = df[OPEN].iloc[i], df[HIGH].iloc[i], df[LOW].iloc[i], df[CLOSE].iloc[i]
    if np.isnan([o, h, lo, c]).any():
        continue
    x = i - view_start + 1
    bull = c >= o
    (bull_wicks if bull else bear_wicks).extend([(x, lo), (x, h), None])
    (bull_bodies if bull else bear_bodies).extend([(x, o), (x, c), None])


def shifted_points(column, shift):
    """(x, value) pairs of a column drawn `shift` periods later (negative: earlier), inside the view."""
    values = df[column].to_numpy(dtype=float)
    pts = []
    for i in range(view_start, n + max(shift, 0)):
        j = i - shift
        if 0 <= j < n and not np.isnan(values[j]):
            pts.append((i - view_start + 1, float(values[j])))
    return pts


tenkan_pts = shifted_points(TENKAN, 0)
kijun_pts = shifted_points(KIJUN, 0)
span_a_pts = shifted_points(SPAN_A, SHIFT)
span_b_pts = shifted_points(SPAN_B, SHIFT)
chikou_pts = shifted_points(CHIKOU, -SHIFT)

# Price range for the y-axis
all_p = [v for _, v in span_a_pts + span_b_pts + tenkan_pts + kijun_pts + chikou_pts]
all_p += [v for v in df[HIGH].iloc[view_start:] if not np.isnan(v)]
all_p += [v for v in df[LOW].iloc[view_start:] if not np.isnan(v)]
p_min, p_max = min(all_p), max(all_p)
p_pad = (p_max - p_min) * 0.06

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        BULL_CLR,
        BEAR_CLR,
        BULL_CLR,
        BEAR_CLR,
        TENKAN_CLR,
        KIJUN_CLR,
        SPAN_A_CLR,
        SPAN_B_CLR,
        CHIKOU_CLR,
        INK_MUTED,
    ),
    stroke_width=2.5,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
)

title = "indicator-ichimoku · python · pygal · anyplot.ai"
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    x_title=DATE,
    y_title="Price ($)",
    show_dots=False,
    show_x_guides=False,
    show_y_guides=True,
    allow_interruptions=True,
    range=(p_min - p_pad, p_max + p_pad),
    xrange=(0, total_x + 1),
    legend_box_size=22,
    margin=80,
    spacing=20,
    tooltip_border_radius=8,
    truncate_legend=-1,
    value_formatter=lambda x: f"${x:.2f}",
    legend_at_bottom=True,
)

chart.x_labels = list(range(1, total_x + 1, 20))
chart.x_value_formatter = lambda x: date_map[int(round(x))].strftime("%b %d") if int(round(x)) in date_map else ""

WICK_W, BODY_W, LINE_W, SPAN_W, CHIKOU_W, REF_W = 8, 24, 5, 5, 6, 2

# (legend title, points, stroke width, linecap, dasharray); a title of None hides the series from the legend
ref_price = float(df[CLOSE].iloc[view_start])
series = [
    (None, bull_wicks, WICK_W, "butt", None),
    (None, bear_wicks, WICK_W, "butt", None),
    ("Bullish Candle", bull_bodies, BODY_W, "butt", None),
    ("Bearish Candle", bear_bodies, BODY_W, "butt", None),
    (f"{TENKAN} ({TENKAN_P})", tenkan_pts, LINE_W, "round", None),
    (f"{KIJUN} ({KIJUN_P})", kijun_pts, LINE_W, "round", None),
    (SPAN_A, span_a_pts, SPAN_W, "round", None),
    (SPAN_B, span_b_pts, SPAN_W, "round", None),
    (CHIKOU, chikou_pts, CHIKOU_W, "round", "12,6"),
    (f"Ref. Close (${ref_price:.0f})", [(1, ref_price), (total_x, ref_price)], REF_W, "butt", "6,8"),
]
for name, pts, width, cap, dash in series:
    style = {"width": width, "linecap": cap}
    if dash:
        style["dasharray"] = dash
    chart.add(name, pts, stroke=True, show_dots=False, stroke_style=style)

# Render SVG; post-process stroke widths (cairosvg ignores pygal's JS-based styling)
svg = chart.render(is_unicode=True)
parts = re.split(r'(?=<g class="series serie-\d+ )', svg)
for k, part in enumerate(parts):
    found = re.match(r'<g class="series serie-(\d+) ', part)
    if found:
        _, _, width, cap, _ = series[int(found.group(1))]
        parts[k] = part.replace(
            'class="line reactive nofill"',
            f'class="line reactive nofill" style="stroke-width:{width};stroke-linecap:{cap}"',
        )
svg = "".join(parts)


# Kumo cloud: translucent polygons between the drawn Span A and Span B paths, in SVG pixel space
def path_pixels(serie_index, count):
    """Pixel (x, y) pairs of one drawn series path, as pygal's own view placed them."""
    found = re.search(rf'<g class="series serie-{serie_index} [^"]*">\s*<path d="([^"]*)"', svg)
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", found.group(1))] if found else []
    return list(zip(nums[0::2], nums[1::2], strict=False)) if len(nums) == 2 * count else []


span_a_px = path_pixels(6, len(span_a_pts))
span_b_px = path_pixels(7, len(span_b_pts))
if span_a_px and span_b_px:
    a_px = dict(zip((x for x, _ in span_a_pts), span_a_px, strict=True))
    b_px = dict(zip((x for x, _ in span_b_pts), span_b_px, strict=True))
    a_val, b_val = dict(span_a_pts), dict(span_b_pts)
    common_x = sorted(set(a_px) & set(b_px))

    polys = []
    for x1, x2 in zip(common_x[:-1], common_x[1:], strict=True):
        if x2 - x1 > 2:
            continue
        fill = BULL_CLR if (a_val[x1] + a_val[x2]) >= (b_val[x1] + b_val[x2]) else BEAR_CLR
        corners = [a_px[x1], a_px[x2], b_px[x2], b_px[x1]]
        coords = " ".join(f"{px:.1f},{py:.1f}" for px, py in corners)
        polys.append(f'<polygon points="{coords}" fill="{fill}" fill-opacity="{CLOUD_OPA}" stroke="none" />')

    if polys:
        svg = svg.replace('<g class="series serie-0', "\n".join(polys) + '\n<g class="series serie-0', 1)

# Save PNG and interactive HTML
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(svg)
