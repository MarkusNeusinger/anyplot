"""anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception: finance up/down maps to green/red
COLOR_UP = IMPRINT_PALETTE[0]  # brand green — bullish candles & cloud
COLOR_DOWN = IMPRINT_PALETTE[4]  # matte red — bearish candles & cloud
COLOR_TENKAN = IMPRINT_PALETTE[1]  # lavender — Tenkan-sen
COLOR_KIJUN = IMPRINT_PALETTE[2]  # blue — Kijun-sen
COLOR_CHIKOU = IMPRINT_PALETTE[3]  # ochre — Chikou Span

# Constants — standard Ichimoku parameters (9, 26, 52); the cloud and Chikou Span shift by DISPLACEMENT
TENKAN_PERIOD, KIJUN_PERIOD, SENKOU_B_PERIOD, DISPLACEMENT = 9, 26, 52, 26
VISIBLE_DAYS = 120  # trading days of candles shown; earlier days only feed the lookbacks

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (USD)"  # role: open
HIGH = "High (USD)"  # role: high
LOW = "Low (USD)"  # role: low
CLOSE = "Close (USD)"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# 200 trading days with uptrend → consolidation → breakdown → recovery
np.random.seed(42)
n_days = 200
dates = pd.bdate_range(start="2024-01-02", periods=n_days)

trend = np.concatenate(
    [np.linspace(0, 0.12, 60), np.linspace(0.12, 0.10, 30), np.linspace(0.10, -0.08, 50), np.linspace(-0.08, 0.02, 60)]
)
noise = np.random.randn(n_days) * 0.008
returns = np.diff(trend, prepend=trend[0]) + noise
price_series = 155 * np.exp(np.cumsum(returns))

open_prices = price_series * (1 + np.random.uniform(-0.005, 0.005, n_days))
close_prices = price_series * (1 + np.random.uniform(-0.012, 0.012, n_days))
intraday_ranges = price_series * np.random.uniform(0.008, 0.025, n_days)
low_prices = np.minimum(open_prices, close_prices) - np.random.uniform(0.2, 0.8, n_days) * intraday_ranges
high_prices = np.maximum(open_prices, close_prices) + np.random.uniform(0.2, 0.8, n_days) * intraday_ranges

df = pd.DataFrame({DATE: dates, OPEN: open_prices, HIGH: high_prices, LOW: low_prices, CLOSE: close_prices})

# Plot: reads only df and the constants above
# Extend the calendar by one displacement of future trading days: the cloud runs into them, price does not
n_real = len(df)
future_dates = pd.bdate_range(df[DATE].iloc[-1], periods=DISPLACEMENT + 1)[1:]
ext = pd.concat([df, pd.DataFrame({DATE: future_dates})], ignore_index=True)

tenkan_all = (ext[HIGH].rolling(TENKAN_PERIOD).max() + ext[LOW].rolling(TENKAN_PERIOD).min()) / 2
kijun_all = (ext[HIGH].rolling(KIJUN_PERIOD).max() + ext[LOW].rolling(KIJUN_PERIOD).min()) / 2
senkou_b_mid = (ext[HIGH].rolling(SENKOU_B_PERIOD).max() + ext[LOW].rolling(SENKOU_B_PERIOD).min()) / 2
span_a_all = ((tenkan_all + kijun_all) / 2).shift(DISPLACEMENT)
span_b_all = senkou_b_mid.shift(DISPLACEMENT)
chikou_all = ext[CLOSE].shift(-DISPLACEMENT)

# Trim to the visible window (candles) plus the future stretch that holds only the cloud
start = n_real - VISIBLE_DAYS
view = ext.iloc[start:].reset_index(drop=True)
tenkan = tenkan_all.iloc[start:].reset_index(drop=True)
kijun = kijun_all.iloc[start:].reset_index(drop=True)
span_a = span_a_all.iloc[start:].reset_index(drop=True)
span_b = span_b_all.iloc[start:].reset_index(drop=True)
chikou = chikou_all.iloc[start:].reset_index(drop=True)

date_nums = mdates.date2num(view[DATE])
candles = view[CLOSE].notna().to_numpy()
bullish = (view[CLOSE] >= view[OPEN]).to_numpy() & candles
bearish = (view[CLOSE] < view[OPEN]).to_numpy() & candles
candle_colors = np.where(bullish, COLOR_UP, COLOR_DOWN)
width = 0.65

# Canvas — landscape 3200×1800 px (hard contract)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Candlestick wicks
ax.vlines(
    date_nums[candles], view[LOW][candles], view[HIGH][candles], colors=candle_colors[candles], linewidth=0.8, zorder=3
)

# Candlestick bodies — split bullish/bearish for CVD redundant encoding
body_bottoms = np.where(bullish, view[OPEN], view[CLOSE])
body_heights = np.abs(view[CLOSE] - view[OPEN]).to_numpy()
body_heights = np.where(body_heights < 0.01, 0.01, body_heights)
# Bullish: solid fill, no special edge
ax.bar(
    date_nums[bullish],
    body_heights[bullish],
    bottom=body_bottoms[bullish],
    width=width,
    color=COLOR_UP,
    edgecolor=COLOR_UP,
    linewidth=0.4,
    zorder=4,
)
# Bearish: dark edge stroke provides shape-based CVD cue beyond color
ax.bar(
    date_nums[bearish],
    body_heights[bearish],
    bottom=body_bottoms[bearish],
    width=width,
    color=COLOR_DOWN,
    edgecolor=COLOR_DOWN,
    linewidth=0.4,
    zorder=4,
)

# Kumo (cloud) — filled between Senkou Span A and B, running on past the last candle
valid_cloud = (span_a.notna() & span_b.notna()).to_numpy()
cloud_dates = date_nums[valid_cloud]
cloud_a = span_a[valid_cloud].to_numpy()
cloud_b = span_b[valid_cloud].to_numpy()

ax.fill_between(
    cloud_dates, cloud_a, cloud_b, where=cloud_a >= cloud_b, color=COLOR_UP, alpha=0.18, interpolate=True, zorder=1
)
ax.fill_between(
    cloud_dates, cloud_a, cloud_b, where=cloud_a < cloud_b, color=COLOR_DOWN, alpha=0.18, interpolate=True, zorder=1
)
ax.plot(cloud_dates, cloud_a, color=COLOR_UP, linewidth=0.8, alpha=0.5, zorder=2)
ax.plot(cloud_dates, cloud_b, color=COLOR_DOWN, linewidth=0.8, alpha=0.5, zorder=2)

# Tenkan-sen
tenkan_valid = tenkan.notna().to_numpy()
ax.plot(date_nums[tenkan_valid], tenkan[tenkan_valid], color=COLOR_TENKAN, linewidth=1.5, alpha=0.9, zorder=5)

# Kijun-sen
kijun_valid = kijun.notna().to_numpy()
ax.plot(date_nums[kijun_valid], kijun[kijun_valid], color=COLOR_KIJUN, linewidth=1.5, alpha=0.9, zorder=5)

# Chikou Span (lagging, plotted 26 periods in the past)
chikou_valid = chikou.notna().to_numpy()
ax.plot(
    date_nums[chikou_valid],
    chikou[chikou_valid],
    color=COLOR_CHIKOU,
    linewidth=1.2,
    alpha=0.65,
    linestyle="--",
    zorder=2,
)

# TK crossover signals
tenkan_vals = tenkan.to_numpy()
kijun_vals = kijun.to_numpy()
for i in range(1, len(view)):
    if np.isnan(tenkan_vals[i]) or np.isnan(kijun_vals[i]):
        continue
    if np.isnan(tenkan_vals[i - 1]) or np.isnan(kijun_vals[i - 1]):
        continue
    if tenkan_vals[i - 1] >= kijun_vals[i - 1] and tenkan_vals[i] < kijun_vals[i]:
        ax.annotate(
            "TK↓",
            xy=(date_nums[i], kijun_vals[i]),
            fontsize=8,
            fontweight="bold",
            color=COLOR_DOWN,
            ha="center",
            va="bottom",
            xytext=(0, 6),
            textcoords="offset points",
            zorder=10,
        )
    elif tenkan_vals[i - 1] <= kijun_vals[i - 1] and tenkan_vals[i] > kijun_vals[i]:
        ax.annotate(
            "TK↑",
            xy=(date_nums[i], kijun_vals[i]),
            fontsize=8,
            fontweight="bold",
            color=COLOR_UP,
            ha="center",
            va="top",
            xytext=(0, -6),
            textcoords="offset points",
            zorder=10,
        )

# Date axis formatting
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
ax.tick_params(axis="x", rotation=25)

# Chrome — theme-adaptive
title = "indicator-ichimoku · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=8)
ax.set_xlabel(DATE, fontsize=10, color=INK)
ax.set_ylabel("Price (USD)", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(0.5)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_linewidth(0.5)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("$%.0f"))
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_axisbelow(True)

# Y-axis limits with padding
y_min = min(view[LOW].min(), span_a.min(), span_b.min())
y_max = max(view[HIGH].max(), span_a.max(), span_b.max())
y_pad = (y_max - y_min) * 0.08
ax.set_ylim(y_min - y_pad, y_max + y_pad)

# Legend
legend_handles = [
    mpatches.Patch(color=COLOR_UP, label="Bullish candle / cloud"),
    mpatches.Patch(color=COLOR_DOWN, label="Bearish candle / cloud"),
    plt.Line2D([0], [0], color=COLOR_TENKAN, linewidth=1.5, label=f"Tenkan-sen ({TENKAN_PERIOD})"),
    plt.Line2D([0], [0], color=COLOR_KIJUN, linewidth=1.5, label=f"Kijun-sen ({KIJUN_PERIOD})"),
    plt.Line2D([0], [0], color=COLOR_CHIKOU, linewidth=1.2, linestyle="--", alpha=0.65, label="Chikou Span"),
    plt.Line2D([0], [0], color=COLOR_UP, linewidth=0.8, alpha=0.5, label="Senkou Span A"),
    plt.Line2D([0], [0], color=COLOR_DOWN, linewidth=0.8, alpha=0.5, label="Senkou Span B"),
]
leg = ax.legend(
    handles=legend_handles,
    fontsize=8,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.2),
    framealpha=0.95,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    ncol=4,
    columnspacing=1.2,
    handletextpad=0.4,
)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.07, right=0.97, top=0.93, bottom=0.25)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
