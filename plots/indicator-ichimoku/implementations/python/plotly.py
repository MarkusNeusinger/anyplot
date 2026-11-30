""" anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — semantic bull/bear anchor, Imprint positions 2–4 for indicator lines
BULL_COLOR = "#009E73"  # Imprint brand green — bullish/gain (semantic exception)
BEAR_COLOR = "#AE3030"  # Imprint matte red  — bearish/loss (semantic exception)
TENKAN_COLOR = "#C475FD"  # Imprint lavender (pos 2)
KIJUN_COLOR = "#4467A3"  # Imprint blue     (pos 3)
CHIKOU_COLOR = "#BD8233"  # Imprint ochre    (pos 4)
CLOUD_BULL = "rgba(0,158,115,0.20)"  # BULL at 20% opacity
CLOUD_BEAR = "rgba(174,48,48,0.25)"  # BEAR at 25% opacity — improved dark-theme visibility

# Constants
TENKAN_PERIOD, KIJUN_PERIOD, SENKOU_B_PERIOD = 9, 26, 52  # standard Ichimoku parameters
SHIFT = KIJUN_PERIOD  # Senkou spans lead and the Chikou span lags by one Kijun period

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close
TENKAN = "Tenkan-sen"  # role: tenkan_sen
KIJUN = "Kijun-sen"  # role: kijun_sen
SPAN_A = "Senkou Span A"  # role: senkou_span_a
SPAN_B = "Senkou Span B"  # role: senkou_span_b
CHIKOU = "Chikou Span"  # role: chikou_span

# Data: replace this block with your own OHLC table, for example df = pd.read_csv("prices.csv", parse_dates=[DATE])
np.random.seed(42)
n_days = 200
dates = pd.date_range(start="2023-06-01", periods=n_days, freq="B")

price = 150.0
drift = np.concatenate(
    [np.full(50, 0.15), np.full(40, -0.10), np.full(30, 0.25), np.full(40, -0.05), np.full(40, 0.20)]
)
opens, highs, lows, closes = [], [], [], []

for i in range(n_days):
    open_price = price
    change = np.random.randn() * 1.8 + drift[i]
    close_price = open_price + change
    high_price = max(open_price, close_price) + abs(np.random.randn()) * 1.2
    low_price = min(open_price, close_price) - abs(np.random.randn()) * 1.2
    opens.append(open_price)
    highs.append(high_price)
    lows.append(low_price)
    closes.append(close_price)
    price = close_price

df = pd.DataFrame({DATE: dates, OPEN: opens, HIGH: highs, LOW: lows, CLOSE: closes})

# Plot: Ichimoku components (9, 26, 52) derived from df
df = df.sort_values(DATE).reset_index(drop=True)
mid_9 = (df[HIGH].rolling(TENKAN_PERIOD).max() + df[LOW].rolling(TENKAN_PERIOD).min()) / 2
mid_26 = (df[HIGH].rolling(KIJUN_PERIOD).max() + df[LOW].rolling(KIJUN_PERIOD).min()) / 2
mid_52 = (df[HIGH].rolling(SENKOU_B_PERIOD).max() + df[LOW].rolling(SENKOU_B_PERIOD).min()) / 2

# Extend the time axis by SHIFT business days so the leading spans run past the last candle
future_dates = pd.bdate_range(df[DATE].iloc[-1], periods=SHIFT + 1)[1:]
ich = pd.DataFrame({DATE: pd.concat([df[DATE], pd.Series(future_dates)], ignore_index=True)})
for col in (OPEN, HIGH, LOW, CLOSE):
    ich[col] = df[col]
ich[TENKAN] = mid_9
ich[KIJUN] = mid_26
ich[SPAN_A] = ((mid_9 + mid_26) / 2).reindex(ich.index).shift(SHIFT)
ich[SPAN_B] = mid_52.reindex(ich.index).shift(SHIFT)
ich[CHIKOU] = df[CLOSE].shift(-SHIFT)

# Trim to where both spans exist; one extra row removes the isolated start dot of the cloud
spans_valid = ich[SPAN_A].notna() & ich[SPAN_B].notna()
start_idx = min(spans_valid.idxmax() + 1, len(df) - 1) if spans_valid.any() else 0
ich = ich.iloc[start_idx:].reset_index(drop=True)
tenkan_sen, kijun_sen = ich[TENKAN], ich[KIJUN]

# Convert dates to strings — kaleido cannot JSON-serialize pandas Timestamps
ich[DATE] = ich[DATE].dt.strftime("%Y-%m-%d")

fig = go.Figure()

# Kumo (cloud) — fill between Senkou Span A and B, colored by trend direction
span_a_vals = ich[SPAN_A].values
span_b_vals = ich[SPAN_B].values
date_vals = ich[DATE].values

valid_mask = ~(np.isnan(span_a_vals) | np.isnan(span_b_vals))
valid_dates = date_vals[valid_mask]
valid_a = span_a_vals[valid_mask]
valid_b = span_b_vals[valid_mask]

i = 0
while i < len(valid_dates):
    bullish = valid_a[i] >= valid_b[i]
    j = i + 1
    while j < len(valid_dates) and (valid_a[j] >= valid_b[j]) == bullish:
        j += 1
    if j < len(valid_dates):
        j += 1
    seg_dates = valid_dates[i:j]
    seg_a = valid_a[i:j]
    seg_b = valid_b[i:j]
    fig.add_trace(
        go.Scatter(
            x=np.concatenate([seg_dates, seg_dates[::-1]]),
            y=np.concatenate([seg_a, seg_b[::-1]]),
            mode="lines",
            fill="toself",
            fillcolor=CLOUD_BULL if bullish else CLOUD_BEAR,
            line={"width": 0},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    i = j - 1 if j < len(valid_dates) else j

# Senkou Span A line
fig.add_trace(
    go.Scatter(
        x=ich[DATE],
        y=ich[SPAN_A],
        mode="lines",
        line={"color": BULL_COLOR, "width": 1.5, "dash": "dot"},
        name=SPAN_A,
        hovertemplate="Span A: $%{y:.2f}<extra></extra>",
    )
)

# Senkou Span B line
fig.add_trace(
    go.Scatter(
        x=ich[DATE],
        y=ich[SPAN_B],
        mode="lines",
        line={"color": BEAR_COLOR, "width": 1.5, "dash": "dot"},
        name=SPAN_B,
        hovertemplate="Span B: $%{y:.2f}<extra></extra>",
    )
)

# Candlestick chart
fig.add_trace(
    go.Candlestick(
        x=ich[DATE],
        open=ich[OPEN],
        high=ich[HIGH],
        low=ich[LOW],
        close=ich[CLOSE],
        increasing={"line": {"color": BULL_COLOR, "width": 1.5}, "fillcolor": BULL_COLOR},
        decreasing={"line": {"color": BEAR_COLOR, "width": 1.5}, "fillcolor": BEAR_COLOR},
        name="OHLC",
        hovertemplate=(
            "<b>%{x|%b %d, %Y}</b><br>O: $%{open:.2f} H: $%{high:.2f}<br>L: $%{low:.2f} C: $%{close:.2f}<extra></extra>"
        ),
    )
)

# Tenkan-sen (conversion line)
fig.add_trace(
    go.Scatter(
        x=ich[DATE],
        y=ich[TENKAN],
        mode="lines",
        line={"color": TENKAN_COLOR, "width": 2},
        name=f"{TENKAN} ({TENKAN_PERIOD})",
        hovertemplate="Tenkan: $%{y:.2f}<extra></extra>",
    )
)

# Kijun-sen (base line)
fig.add_trace(
    go.Scatter(
        x=ich[DATE],
        y=ich[KIJUN],
        mode="lines",
        line={"color": KIJUN_COLOR, "width": 2},
        name=f"{KIJUN} ({KIJUN_PERIOD})",
        hovertemplate="Kijun: $%{y:.2f}<extra></extra>",
    )
)

# Chikou Span (lagging line, shifted 26 periods into the past)
fig.add_trace(
    go.Scatter(
        x=ich[DATE],
        y=ich[CHIKOU],
        mode="lines",
        line={"color": CHIKOU_COLOR, "width": 1.5, "dash": "dash"},
        name=CHIKOU,
        hovertemplate="Chikou: $%{y:.2f}<extra></extra>",
    )
)

# Title — scale font size for total length
title_text = "Ichimoku Cloud Overlay · indicator-ichimoku · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title_text)))

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title_text, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": DATE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": "%b %Y",
        "rangeslider": {"visible": False},
        "rangebreaks": [{"bounds": ["sat", "mon"]}],
        "showgrid": False,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "zeroline": False,
        "mirror": False,
    },
    yaxis={
        "title": {"text": "Price (USD)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickprefix": "$",
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
    },
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.5,
        "y": 1.02,
        "xanchor": "center",
        "yanchor": "bottom",
        "orientation": "h",
    },
    margin={"l": 80, "r": 40, "t": 110, "b": 60},
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 10, "bordercolor": INK_SOFT},
)

# Annotate the first bullish TK Cross (Tenkan crosses above Kijun)
tk_diff = tenkan_sen - kijun_sen
for idx in range(1, len(tk_diff)):
    if pd.notna(tk_diff.iloc[idx]) and pd.notna(tk_diff.iloc[idx - 1]):
        if tk_diff.iloc[idx - 1] < 0 and tk_diff.iloc[idx] >= 0:
            fig.add_annotation(
                x=ich[DATE].iloc[idx],
                y=ich[TENKAN].iloc[idx],
                text="<b>Bullish TK Cross</b>",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.2,
                arrowcolor=BULL_COLOR,
                ax=0,
                ay=-50,
                font={"size": 10, "color": BULL_COLOR},
                bgcolor=ELEVATED_BG,
                bordercolor=BULL_COLOR,
                borderwidth=1.5,
                borderpad=4,
            )
            break

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
