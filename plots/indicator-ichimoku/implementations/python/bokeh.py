"""anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os
import sys
import time
from pathlib import Path


# Prevent this script (bokeh.py) from shadowing the installed bokeh package when
# Python adds its own directory to sys.path[0] on direct invocation.
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Legend, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic assignments for Ichimoku components
COLOR_BULL_CANDLE = "#009E73"  # Imprint green — bullish (up) candles
COLOR_BEAR_CANDLE = "#AE3030"  # Imprint matte red — bearish (down) candles
COLOR_TENKAN = "#C475FD"  # Imprint lavender — Tenkan-sen (9-period)
COLOR_KIJUN = "#4467A3"  # Imprint blue — Kijun-sen (26-period)
COLOR_CHIKOU = "#BD8233"  # Imprint ochre — Chikou Span (lagging)
COLOR_CLOUD_BULL = "#009E73"  # Imprint green — bullish cloud (Span A >= Span B)
COLOR_CLOUD_BEAR = "#AE3030"  # Imprint matte red — bearish cloud (Span B > Span A)

# Columns
DATE = "date"  # role: date
OPEN = "open"  # role: open
HIGH = "high"  # role: high
LOW = "low"  # role: low
CLOSE = "close"  # role: close
TENKAN = "tenkan"  # role: tenkan_sen
KIJUN = "kijun"  # role: kijun_sen
CHIKOU = "chikou"  # role: chikou_span
SPAN_A = "span_a"  # role: senkou_span_a
SPAN_B = "span_b"  # role: senkou_span_b

# Data — 200 trading days of OHLC with trending phases for Ichimoku analysis
np.random.seed(42)
n_days = 200
start_price = 180.0
dates = pd.date_range(start="2024-01-02", periods=n_days, freq="B")

returns = np.random.randn(n_days) * 0.014
returns[:50] += 0.002
returns[50:100] -= 0.003
returns[100:150] += 0.004
returns[150:] -= 0.001
close_prices = start_price * np.cumprod(1 + returns)
open_prices = np.concatenate([[start_price], close_prices[:-1]])

daily_range = np.abs(np.random.randn(n_days)) * 0.01 * close_prices
high_prices = np.maximum(open_prices, close_prices) + daily_range
low_prices = np.minimum(open_prices, close_prices) - daily_range

# Ichimoku components using standard parameters (9, 26, 52)
high_s, low_s = pd.Series(high_prices), pd.Series(low_prices)
tenkan_sen = ((high_s.rolling(9).max() + low_s.rolling(9).min()) / 2).values
kijun_sen = ((high_s.rolling(26).max() + low_s.rolling(26).min()) / 2).values
senkou_a_unshifted = (tenkan_sen + kijun_sen) / 2
senkou_b_unshifted = ((high_s.rolling(52).max() + low_s.rolling(52).min()) / 2).values

# Senkou Spans shifted 26 periods into the future
future_dates = pd.date_range(start=dates[-1] + pd.tseries.offsets.BDay(1), periods=26, freq="B")
all_dates = dates.union(future_dates)

senkou_span_a = np.full(n_days + 26, np.nan)
senkou_span_b = np.full(n_days + 26, np.nan)
senkou_span_a[26:] = senkou_a_unshifted
senkou_span_b[26:] = senkou_b_unshifted

# Chikou Span: close shifted 26 periods into the past
chikou_span = np.full(n_days, np.nan)
chikou_span[: n_days - 26] = close_prices[26:]

pad = np.full(len(all_dates) - n_days, np.nan)
df = pd.DataFrame(
    {
        DATE: all_dates,
        OPEN: np.concatenate([open_prices, pad]),
        HIGH: np.concatenate([high_prices, pad]),
        LOW: np.concatenate([low_prices, pad]),
        CLOSE: np.concatenate([close_prices, pad]),
        TENKAN: np.concatenate([tenkan_sen, pad]),
        KIJUN: np.concatenate([kijun_sen, pad]),
        CHIKOU: np.concatenate([chikou_span, pad]),
        SPAN_A: senkou_span_a,
        SPAN_B: senkou_span_b,
    }
)

# Plot
hist = df[df[OPEN].notna()].copy()
hist["date_str"] = hist[DATE].dt.strftime("%b %d, %Y")
hist["bullish"] = hist[CLOSE] >= hist[OPEN]
source_bull = ColumnDataSource(hist[hist["bullish"]])
source_bear = ColumnDataSource(hist[~hist["bullish"]])

cloud = df.dropna(subset=[SPAN_A, SPAN_B])
# Both Kumo areas share the full cloud rows; where the other regime holds, the area has zero height
# (lower edge = upper edge), so no fill bridges the gap between two stretches of the same regime.
is_bull = cloud[SPAN_A] >= cloud[SPAN_B]
cloud = cloud.assign(
    bull_low=np.where(is_bull, cloud[SPAN_B], cloud[SPAN_A]), bear_high=np.where(is_bull, cloud[SPAN_A], cloud[SPAN_B])
)

# Figure — 3200×1800, toolbar off for PNG, min_border reserves room for large labels
p = figure(
    width=3200,
    height=1800,
    x_axis_type="datetime",
    title="indicator-ichimoku · python · bokeh · anyplot.ai",
    x_axis_label="Date",
    y_axis_label="Price ($)",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

x_pad = pd.Timedelta(days=3)
p.x_range = Range1d(start=hist[DATE].iloc[min(51, len(hist) - 1)] - x_pad, end=df[DATE].iloc[-1] + x_pad)

# Kumo (cloud) — filled area between Senkou Span A and B, alpha raised for thin regions
cloud_source = ColumnDataSource(cloud)
r_cloud_bull = p.varea(
    x=DATE, y1="bull_low", y2=SPAN_A, source=cloud_source, fill_color=COLOR_CLOUD_BULL, fill_alpha=0.28
)
r_cloud_bear = p.varea(
    x=DATE, y1=SPAN_A, y2="bear_high", source=cloud_source, fill_color=COLOR_CLOUD_BEAR, fill_alpha=0.28
)

# Cloud boundary lines
r_span_a = p.line(x=DATE, y=SPAN_A, source=cloud_source, line_color=COLOR_CLOUD_BULL, line_width=2.5, line_alpha=0.85)
r_span_b = p.line(x=DATE, y=SPAN_B, source=cloud_source, line_color=COLOR_CLOUD_BEAR, line_width=2.5, line_alpha=0.85)

# Candlestick wicks and bodies
candle_width = 0.6 * 24 * 60 * 60 * 1000
p.segment(x0=DATE, y0=HIGH, x1=DATE, y1=LOW, source=source_bull, color=COLOR_BULL_CANDLE, line_width=2)
p.segment(x0=DATE, y0=HIGH, x1=DATE, y1=LOW, source=source_bear, color=COLOR_BEAR_CANDLE, line_width=2)

bull_bars = p.vbar(
    x=DATE,
    top=CLOSE,
    bottom=OPEN,
    width=candle_width,
    source=source_bull,
    fill_color=COLOR_BULL_CANDLE,
    line_color=COLOR_BULL_CANDLE,
)
bear_bars = p.vbar(
    x=DATE,
    top=OPEN,
    bottom=CLOSE,
    width=candle_width,
    source=source_bear,
    fill_color=COLOR_BEAR_CANDLE,
    line_color=COLOR_BEAR_CANDLE,
)

# Ichimoku lines — Tenkan and Kijun with strong visual weight
line_df = hist.dropna(subset=[TENKAN, KIJUN])
line_source = ColumnDataSource(line_df)

r_tenkan = p.line(x=DATE, y=TENKAN, source=line_source, line_color=COLOR_TENKAN, line_width=3.5)
r_kijun = p.line(x=DATE, y=KIJUN, source=line_source, line_color=COLOR_KIJUN, line_width=3.5)

# Chikou Span — wider line improves visibility in dense candlestick areas
r_chikou = p.line(
    x=DATE,
    y=CHIKOU,
    source=ColumnDataSource(hist.dropna(subset=[CHIKOU])),
    line_color=COLOR_CHIKOU,
    line_width=3.5,
    line_dash="dashed",
)

# TK Cross BoxAnnotation — highlights first bullish Tenkan/Kijun crossover
cross = np.sign(line_df[TENKAN] - line_df[KIJUN]).diff()
bullish_crosses = line_df[cross > 0]

if len(bullish_crosses) > 0:
    cross_date = bullish_crosses[DATE].iloc[0]
    cross_price = bullish_crosses[TENKAN].iloc[0]
    p.add_layout(
        BoxAnnotation(
            left=cross_date - pd.Timedelta(days=8),
            right=cross_date + pd.Timedelta(days=8),
            fill_alpha=0.10,
            fill_color=COLOR_TENKAN,
            line_color=COLOR_TENKAN,
            line_alpha=0.4,
            line_width=2,
        )
    )
    p.add_layout(
        Label(
            x=cross_date,
            y=cross_price + 3,
            text="TK Cross",
            text_font_size="26pt",
            text_color=COLOR_TENKAN,
            text_font_style="bold",
            text_alpha=0.9,
        )
    )

# Legend — theme-adaptive, placed in right panel
legend_items = [
    ("Tenkan-sen (9)", [r_tenkan]),
    ("Kijun-sen (26)", [r_kijun]),
    ("Chikou Span", [r_chikou]),
    ("Senkou A", [r_span_a]),
    ("Senkou B", [r_span_b]),
    ("Kumo (bullish)", [r_cloud_bull]),
    ("Kumo (bearish)", [r_cloud_bear]),
]
legend = Legend(items=legend_items, location="top_left")
legend.label_text_font_size = "28pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 30
legend.glyph_width = 40
legend.spacing = 12
legend.padding = 15
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.92
legend.border_line_color = INK_SOFT
legend.border_line_width = 1
p.add_layout(legend, "right")

# Hover tooltip for candlesticks
p.add_tools(
    HoverTool(
        renderers=[bull_bars, bear_bars],
        tooltips=[
            ("Date", "@date_str"),
            ("Open", f"@{{{OPEN}}}{{$0.00}}"),
            ("High", f"@{{{HIGH}}}{{$0.00}}"),
            ("Low", f"@{{{LOW}}}{{$0.00}}"),
            ("Close", f"@{{{CLOSE}}}{{$0.00}}"),
        ],
        mode="vline",
    )
)

# Text sizing for 3200×1800
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.yaxis.formatter = NumeralTickFormatter(format="$0")

# Grid — y-axis only, subtle dashed lines
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.ygrid.grid_line_width = 1
p.ygrid.grid_line_dash = [4, 4]

# Axis chrome — theme-adaptive
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 1
p.yaxis.axis_line_width = 1
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save HTML (interactive artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with Selenium — avoids export_png chromedriver snap issues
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

# Chrome headless has ~139 px of browser chrome overhead; resize so the
# viewport (window.innerHeight) is exactly H, not H minus that overhead.
vh = driver.execute_script("return window.innerHeight")
if vh != H:
    driver.set_window_size(W, H + (H - vh))

driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the browser page in the page colour so the canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
