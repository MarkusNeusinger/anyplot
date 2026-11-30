"""anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order); financial convention reassigns green/red to up/down
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]  # bullish candles and cloud
DOWN_COLOR = IMPRINT_PALETTE[4]  # bearish candles and cloud
TENKAN_COLOR = IMPRINT_PALETTE[1]
KIJUN_COLOR = IMPRINT_PALETTE[2]
CHIKOU_COLOR = IMPRINT_PALETTE[3]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants — standard Ichimoku parameters and drawing values
TENKAN_PERIOD, KIJUN_PERIOD, SENKOU_B_PERIOD, DISPLACEMENT = 9, 26, 52, 26
CLOUD_ALPHA = 0.18
MIN_BODY = 0.12  # smallest drawn candle body, so a doji stays visible

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv", parse_dates=["Date"])
np.random.seed(777)
n_days = 220
dates = pd.date_range("2024-01-02", periods=n_days, freq="B")
price = 145.0
drift = np.concatenate(
    [
        np.linspace(0.3, 0.8, 60),
        np.linspace(0.8, -0.2, 40),
        np.linspace(-0.2, -0.7, 40),
        np.linspace(-0.7, 0.5, 45),
        np.linspace(0.5, 0.9, 35),
    ]
)
opens, highs, lows, closes = [], [], [], []
for i in range(n_days):
    change = drift[i] + np.random.randn() * 1.8
    volatility = abs(np.random.randn()) * 1.2 + 0.5
    open_price = price
    close_price = price + change
    high_price = max(open_price, close_price) + abs(np.random.randn()) * volatility
    low_price = min(open_price, close_price) - abs(np.random.randn()) * volatility
    opens.append(open_price)
    highs.append(high_price)
    lows.append(low_price)
    closes.append(close_price)
    price = close_price

df = pd.DataFrame({DATE: dates, OPEN: opens, HIGH: highs, LOW: lows, CLOSE: closes})

# Plot
n = len(df)
span = n + DISPLACEMENT  # candle positions plus the future stretch the cloud runs into
high, low, close = df[HIGH], df[LOW], df[CLOSE]


def midpoint(period):
    return (high.rolling(period).max() + low.rolling(period).min()) / 2


tenkan = midpoint(TENKAN_PERIOD)
kijun = midpoint(KIJUN_PERIOD)
senkou_a_now = (tenkan + kijun) / 2
senkou_b_now = midpoint(SENKOU_B_PERIOD)
# Senkou Spans shift 26 periods ahead: position i holds the value computed at i - 26
senkou_a = pd.Series(senkou_a_now.to_numpy(), index=np.arange(n) + DISPLACEMENT).reindex(range(span))
senkou_b = pd.Series(senkou_b_now.to_numpy(), index=np.arange(n) + DISPLACEMENT).reindex(range(span))
chikou = close.shift(-DISPLACEMENT)  # close plotted 26 periods into the past

# Visible window: skip the stretch where the lookbacks are not yet filled
start = min(SENKOU_B_PERIOD + DISPLACEMENT + 2, n // 2)
x = np.arange(n) - start  # candle positions, 0 at the first visible candle
visible = x >= 0
fut_dates = pd.bdate_range(df[DATE].iloc[-1] + pd.Timedelta(days=1), periods=DISPLACEMENT)
all_dates = pd.DatetimeIndex(df[DATE]).append(fut_dates)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Cloud (Kumo) fill — green where Span A is above, red where Span B is above
cx = np.arange(span) - start
ok = (cx >= 0) & senkou_a.notna().to_numpy() & senkou_b.notna().to_numpy()
sa, sb = senkou_a.to_numpy()[ok], senkou_b.to_numpy()[ok]
ax.fill_between(cx[ok], sa, sb, where=sa >= sb, color=UP_COLOR, alpha=CLOUD_ALPHA, interpolate=True)
ax.fill_between(cx[ok], sa, sb, where=sa < sb, color=DOWN_COLOR, alpha=CLOUD_ALPHA, interpolate=True)

# Senkou Span boundary lines via seaborn lineplot
span_df = pd.DataFrame(
    {
        "pos": np.tile(cx[ok], 2),
        "price": np.concatenate([sa, sb]),
        "line": ["Senkou A"] * len(sa) + ["Senkou B"] * len(sb),
    }
)
sns.lineplot(
    data=span_df,
    x="pos",
    y="price",
    hue="line",
    palette={"Senkou A": UP_COLOR, "Senkou B": DOWN_COLOR},
    linewidth=0.8,
    alpha=0.4,
    ax=ax,
    legend=False,
)

# Candlesticks: wicks, then bodies — bullish filled, bearish hollow (shape redundancy for colorblind safety)
o, h, lo, c = (df[col].to_numpy()[visible] for col in (OPEN, HIGH, LOW, CLOSE))
xv = x[visible]
bull = c >= o
ax.vlines(xv, lo, h, colors=np.where(bull, UP_COLOR, DOWN_COLOR), linewidth=0.7)
body_h = np.maximum(np.abs(c - o), MIN_BODY)
body_bottom = (o + c) / 2 - body_h / 2
ax.bar(xv[bull], body_h[bull], bottom=body_bottom[bull], width=0.5, color=UP_COLOR, edgecolor=UP_COLOR, linewidth=0.4)
ax.bar(xv[~bull], body_h[~bull], bottom=body_bottom[~bull], width=0.5, fill=False, edgecolor=DOWN_COLOR, linewidth=1.0)

# Tenkan-sen, Kijun-sen and Chikou Span in long format for seaborn hue-based rendering
names = {"tenkan": "Tenkan-sen (9)", "kijun": "Kijun-sen (26)", "chikou": "Chikou Span"}
lines_df = pd.concat(
    [
        pd.DataFrame({"pos": x[visible], "price": s.to_numpy()[visible], "indicator": label}).dropna()
        for s, label in ((tenkan, names["tenkan"]), (kijun, names["kijun"]), (chikou, names["chikou"]))
    ],
    ignore_index=True,
)
sns.lineplot(
    data=lines_df,
    x="pos",
    y="price",
    hue="indicator",
    palette={names["tenkan"]: TENKAN_COLOR, names["kijun"]: KIJUN_COLOR, names["chikou"]: CHIKOU_COLOR},
    size="indicator",
    sizes={names["tenkan"]: 1.4, names["kijun"]: 1.6, names["chikou"]: 1.0},
    alpha=0.85,
    ax=ax,
    legend=False,
)

# TK crossover signals via seaborn scatterplot — triangles for directional clarity
diff = (tenkan - kijun).to_numpy()
prev = np.roll(diff, 1)
bull_cross = (prev <= 0) & (diff > 0)
bear_cross = (prev >= 0) & (diff < 0)
cross_mask = (bull_cross | bear_cross) & visible & ~np.isnan(prev)
cross_df = pd.DataFrame(
    {
        "pos": x[cross_mask],
        "price": tenkan.to_numpy()[cross_mask],
        "signal": np.where(bull_cross[cross_mask], "Bullish TK Cross", "Bearish TK Cross"),
    }
)
if len(cross_df):
    sns.scatterplot(
        data=cross_df,
        x="pos",
        y="price",
        hue="signal",
        palette={"Bullish TK Cross": UP_COLOR, "Bearish TK Cross": DOWN_COLOR},
        style="signal",
        markers={"Bullish TK Cross": "^", "Bearish TK Cross": "v"},
        s=55,
        edgecolor=INK_SOFT,
        linewidth=0.7,
        zorder=10,
        ax=ax,
        legend=False,
    )

# X-axis date labels, including the future stretch the cloud runs into
n_visible = span - start
tick_pos = np.arange(0, n_visible, max(1, n_visible // 9))
ax.set_xticks(tick_pos)
ax.set_xticklabels([all_dates[start + p].strftime("%b %d") for p in tick_pos], rotation=30, ha="right", fontsize=8)

# Style
ax.set_xlabel(DATE, fontsize=10)
ax.set_ylabel("Price ($)", fontsize=10)
ax.set_title("indicator-ichimoku · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=8)
ax.tick_params(axis="y", labelsize=8, length=0)
ax.tick_params(axis="x", length=0)
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.xaxis.grid(False)
ax.set_axisbelow(True)

# Axis limits
ax.set_xlim(-1, n_visible + 0.5)
y_lo = np.nanmin(np.concatenate([lo, sa, sb]))
y_hi = np.nanmax(np.concatenate([h, sa, sb]))
y_pad = (y_hi - y_lo) * 0.08
ax.set_ylim(y_lo - y_pad, y_hi + y_pad * 2)

# Legend
legend_handles = [
    Patch(facecolor=UP_COLOR, edgecolor=UP_COLOR, label="Bullish (filled)"),
    Patch(facecolor="none", edgecolor=DOWN_COLOR, linewidth=1.0, label="Bearish (hollow)"),
    Line2D([0], [0], color=TENKAN_COLOR, linewidth=1.4, label=names["tenkan"]),
    Line2D([0], [0], color=KIJUN_COLOR, linewidth=1.6, label=names["kijun"]),
    Line2D([0], [0], color=CHIKOU_COLOR, linewidth=1.0, alpha=0.85, label=names["chikou"]),
    Patch(facecolor=UP_COLOR, alpha=CLOUD_ALPHA, edgecolor="none", label="Bullish Cloud"),
    Patch(facecolor=DOWN_COLOR, alpha=CLOUD_ALPHA, edgecolor="none", label="Bearish Cloud"),
    Line2D(
        [0], [0], marker="^", color="none", markerfacecolor=UP_COLOR, markeredgecolor=INK_SOFT, label="Bullish TK cross"
    ),
    Line2D(
        [0],
        [0],
        marker="v",
        color="none",
        markerfacecolor=DOWN_COLOR,
        markeredgecolor=INK_SOFT,
        label="Bearish TK cross",
    ),
]
ax.legend(
    handles=legend_handles,
    fontsize=8,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.2),
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    ncol=5,
    fancybox=False,
)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
