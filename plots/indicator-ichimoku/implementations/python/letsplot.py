"""anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F405


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# element_line has no alpha argument; lets-plot reads the alpha from an rgba() color
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (full list) — semantic exception: profit/loss maps to green/red
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BULL_COLOR = IMPRINT_PALETTE[0]  # green — bullish candles
BEAR_COLOR = IMPRINT_PALETTE[4]  # matte red — bearish candles
TENKAN_COLOR = IMPRINT_PALETTE[1]  # lavender — Tenkan-sen
KIJUN_COLOR = IMPRINT_PALETTE[2]  # blue — Kijun-sen
CHIKOU_COLOR = IMPRINT_PALETTE[3]  # ochre — Chikou Span
SIGNAL_COLOR = "#DDCC77"  # Imprint amber — TK Crossover signal marker

# Constants: the standard Ichimoku parameters
TENKAN_PERIOD = 9
KIJUN_PERIOD = 26
SENKOU_B_PERIOD = 52
DISPLACEMENT = 26  # Senkou spans shift this far ahead, the Chikou Span this far back

# Columns: set these to your table's column names
DATE = "Trading date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv", parse_dates=[DATE])
np.random.seed(42)
n_days = 200
price = 150.0
opens, highs, lows, closes = [], [], [], []
for _ in range(n_days):
    open_price = price
    close_price = open_price + np.random.randn() * 2.5
    highs.append(max(open_price, close_price) + abs(np.random.randn()) * 1.5)
    lows.append(min(open_price, close_price) - abs(np.random.randn()) * 1.5)
    opens.append(open_price)
    closes.append(close_price)
    price = close_price
df = pd.DataFrame(
    {
        DATE: pd.date_range(start="2024-01-02", periods=n_days, freq="B"),
        OPEN: opens,
        HIGH: highs,
        LOW: lows,
        CLOSE: closes,
    }
)

# Plot: reads only df and the constants above
n_rows = len(df)
x_col, tenkan_col, kijun_col = "x", "tenkan_sen", "kijun_sen"
span_a_col, span_b_col, chikou_col = "senkou_span_a", "senkou_span_b", "chikou_span"

# Ichimoku components from the high/low/close history
tenkan = (df[HIGH].rolling(TENKAN_PERIOD).max() + df[LOW].rolling(TENKAN_PERIOD).min()) / 2
kijun = (df[HIGH].rolling(KIJUN_PERIOD).max() + df[LOW].rolling(KIJUN_PERIOD).min()) / 2
span_a_raw = (tenkan + kijun) / 2
span_b_raw = (df[HIGH].rolling(SENKOU_B_PERIOD).max() + df[LOW].rolling(SENKOU_B_PERIOD).min()) / 2

# Candles and lines live on a numeric bar index; the spans run DISPLACEMENT bars past the last candle
candles = df.copy()
candles[x_col] = np.arange(n_rows)
candles[tenkan_col] = tenkan
candles[kijun_col] = kijun
candles[chikou_col] = df[CLOSE].shift(-DISPLACEMENT)
candles["xmin"] = candles[x_col] - 0.35
candles["xmax"] = candles[x_col] + 0.35
candles["body_low"] = candles[[OPEN, CLOSE]].min(axis=1)
candles["body_high"] = candles[[OPEN, CLOSE]].max(axis=1)
candles["direction"] = np.where(candles[CLOSE] >= candles[OPEN], "Bullish", "Bearish")
candles["date_str"] = candles[DATE].dt.strftime("%b %d, %Y")
for col in (OPEN, HIGH, LOW, CLOSE, tenkan_col, kijun_col):
    candles[f"{col}_tip"] = candles[col].round(2)
candles["change_pct"] = ((candles[CLOSE] - candles[OPEN]) / candles[OPEN] * 100).round(2)

cloud = pd.DataFrame(
    {
        x_col: np.arange(n_rows + DISPLACEMENT),
        span_a_col: pd.Series(span_a_raw.to_numpy(), index=np.arange(n_rows) + DISPLACEMENT).reindex(
            np.arange(n_rows + DISPLACEMENT)
        ),
        span_b_col: pd.Series(span_b_raw.to_numpy(), index=np.arange(n_rows) + DISPLACEMENT).reindex(
            np.arange(n_rows + DISPLACEMENT)
        ),
    }
)

# Visible range starts once the longest lookback is filled
visible = candles.iloc[SENKOU_B_PERIOD:].copy()
cloud = cloud[cloud[x_col] >= SENKOU_B_PERIOD].dropna(subset=[span_a_col, span_b_col])
is_bull = cloud[span_a_col] >= cloud[span_b_col]
cloud = cloud.assign(
    run=(is_bull != is_bull.shift()).cumsum()
)  # one group per contiguous run, so no ribbon bridges a gap
cloud_bull = cloud[is_bull]
cloud_bear = cloud[~is_bull]
chikou_line = visible.dropna(subset=[chikou_col])
tenkan_line = visible.dropna(subset=[tenkan_col])
kijun_line = visible.dropna(subset=[kijun_col])

# Tenkan/Kijun crossovers
above = visible[tenkan_col] > visible[kijun_col]
crossovers = visible[(above != above.shift(1)) & visible[tenkan_col].notna() & visible[kijun_col].notna()].iloc[1:]

# X-axis ticks every 20 bars, dated with business days beyond the last candle
all_dates = pd.date_range(df[DATE].iloc[0], periods=n_rows + DISPLACEMENT, freq="B")
tick_pos = list(range(SENKOU_B_PERIOD, n_rows + DISPLACEMENT, 20))
tick_labels = [all_dates[i].strftime("%b %d") for i in tick_pos]

tip_fmt = (
    layer_tooltips()  # noqa: F405
    .title("@date_str")
    .line(f"Open|$@{{{OPEN}_tip}}")
    .line(f"High|$@{{{HIGH}_tip}}")
    .line(f"Low|$@{{{LOW}_tip}}")
    .line(f"Close|$@{{{CLOSE}_tip}}")
    .line("Change|@{change_pct}%")
)
tenkan_tip = (
    layer_tooltips()  # noqa: F405
    .title("Tenkan-sen")
    .line(f"Value|$@{{{tenkan_col}_tip}}")
)
kijun_tip = (
    layer_tooltips()  # noqa: F405
    .title("Kijun-sen")
    .line(f"Value|$@{{{kijun_col}_tip}}")
)

title = "indicator-ichimoku · python · letsplot · anyplot.ai"
subtitle = (
    "Kumo shifts green→red as the trend reverses; amber diamonds mark TK crossovers; the cloud runs 26 bars ahead"
)

plot = (
    ggplot()  # noqa: F405
    # Kumo cloud — bullish segment (green) and bearish segment (red)
    + geom_ribbon(  # noqa: F405
        aes(x=x_col, ymin=span_b_col, ymax=span_a_col, group="run"),  # noqa: F405
        data=cloud_bull,
        fill=BULL_COLOR,
        alpha=0.15,
        color="transparent",
        tooltips="none",
    )
    + geom_ribbon(  # noqa: F405
        aes(x=x_col, ymin=span_a_col, ymax=span_b_col, group="run"),  # noqa: F405
        data=cloud_bear,
        fill=BEAR_COLOR,
        alpha=0.15,
        color="transparent",
        tooltips="none",
    )
    # Senkou Span A and B boundary lines
    + geom_line(  # noqa: F405
        aes(x=x_col, y=span_a_col),  # noqa: F405
        data=cloud,
        color=BULL_COLOR,
        size=0.6,
        alpha=0.5,
        tooltips="none",
        manual_key=layer_key("Senkou Span A"),  # noqa: F405
    )
    + geom_line(  # noqa: F405
        aes(x=x_col, y=span_b_col),  # noqa: F405
        data=cloud,
        color=BEAR_COLOR,
        size=0.6,
        alpha=0.5,
        tooltips="none",
        manual_key=layer_key("Senkou Span B"),  # noqa: F405
    )
    # Candlestick wicks and bodies
    + geom_segment(  # noqa: F405
        aes(x=x_col, xend=x_col, y=LOW, yend=HIGH, color="direction"),  # noqa: F405
        data=visible,
        size=0.7,
        tooltips=tip_fmt,
    )
    + geom_rect(  # noqa: F405
        aes(xmin="xmin", xmax="xmax", ymin="body_low", ymax="body_high", fill="direction", color="direction"),  # noqa: F405
        data=visible,
        size=0.4,
        tooltips=tip_fmt,
    )
    # Tenkan-sen (conversion line)
    + geom_line(  # noqa: F405
        aes(x=x_col, y=tenkan_col),  # noqa: F405
        data=tenkan_line,
        color=TENKAN_COLOR,
        size=1.2,
        tooltips=tenkan_tip,
        manual_key=layer_key("Tenkan-sen"),  # noqa: F405
    )
    # Kijun-sen (base line)
    + geom_line(  # noqa: F405
        aes(x=x_col, y=kijun_col),  # noqa: F405
        data=kijun_line,
        color=KIJUN_COLOR,
        size=1.2,
        tooltips=kijun_tip,
        manual_key=layer_key("Kijun-sen"),  # noqa: F405
    )
    # Chikou Span (lagging line — close shifted 26 bars back)
    + geom_line(  # noqa: F405
        aes(x=x_col, y=chikou_col),  # noqa: F405
        data=chikou_line,
        color=CHIKOU_COLOR,
        size=1.0,
        alpha=0.85,
        linetype="dashed",
        tooltips="none",
        manual_key=layer_key("Chikou Span"),  # noqa: F405
    )
    # TK crossover signal markers
    + geom_point(  # noqa: F405
        aes(x=x_col, y=tenkan_col),  # noqa: F405
        data=crossovers,
        color=SIGNAL_COLOR,
        fill=SIGNAL_COLOR,
        size=5,
        shape=23,
        stroke=1.5,
        tooltips=layer_tooltips().title("TK Crossover").line("@date_str"),  # noqa: F405
        manual_key=layer_key("TK Crossover"),  # noqa: F405
    )
    + scale_fill_manual(values={"Bullish": BULL_COLOR, "Bearish": BEAR_COLOR})  # noqa: F405
    + scale_color_manual(values={"Bullish": BULL_COLOR, "Bearish": BEAR_COLOR})  # noqa: F405
    + scale_x_continuous(breaks=tick_pos, labels=tick_labels, expand=[0.02, 0])  # noqa: F405
    + labs(x=f"{DATE} ({all_dates[0].year})", y="Price ($)", title=title, subtitle=subtitle)  # noqa: F405
    + guides(fill="none", color="none")  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_border=element_blank(),  # noqa: F405
        axis_title=element_text(size=12, color=INK),  # noqa: F405
        axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        plot_title=element_text(size=16, color=INK, face="bold"),  # noqa: F405
        plot_subtitle=element_text(size=11, color=INK_SOFT, face="italic"),  # noqa: F405
        panel_grid_major_x=element_blank(),  # noqa: F405
        panel_grid_major_y=element_line(color=GRID, size=0.3),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        axis_ticks=element_blank(),  # noqa: F405
        legend_position=[0.05, 0.95],
        legend_justification=[0.0, 1.0],
        legend_title=element_text(size=10, face="bold", color=INK),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),  # noqa: F405
    )
    + ggsize(800, 450)  # noqa: F405
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)  # noqa: F405
ggsave(plot, f"plot-{THEME}.html", path=".")  # noqa: F405
