"""anyplot.ai
candlestick-volume: Stock Candlestick Chart with Volume
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: position 1 for up days, position 5 for down days
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_UP = IMPRINT_PALETTE[0]
COLOR_DOWN = IMPRINT_PALETTE[4]

# Column constants
DATE = "Date"  # role: date
OPEN = "Open ($)"  # role: open
HIGH = "High ($)"  # role: high
LOW = "Low ($)"  # role: low
CLOSE = "Close ($)"  # role: close
VOLUME = "Volume"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv", parse_dates=["Date"])
np.random.seed(42)
n_days = 60
dates = pd.date_range("2024-01-02", periods=n_days, freq="B")  # business days

# Random-walk closes; each open is the previous close
start_price = 150.0
returns = np.random.normal(0.0005, 0.02, n_days)
close = start_price * np.cumprod(1 + returns)
open_prices = np.roll(close, 1)
open_prices[0] = start_price

# High/low extend beyond the body by part of a realistic intraday range
daily_range = np.abs(np.random.normal(0.015, 0.008, n_days)) * close
high = np.maximum(open_prices, close) + daily_range * np.random.uniform(0.3, 0.7, n_days)
low = np.minimum(open_prices, close) - daily_range * np.random.uniform(0.3, 0.7, n_days)

# Volume grows with the size of the daily move
price_change = np.abs(close - open_prices) / open_prices
volume = (5_000_000 * (1 + 3 * price_change) * np.random.uniform(0.7, 1.3, n_days)).astype(int)

df = pd.DataFrame({DATE: dates, OPEN: open_prices, HIGH: high, LOW: low, CLOSE: close, VOLUME: volume})

# Plot
is_up = df[CLOSE] >= df[OPEN]
bar_colors = np.where(is_up, COLOR_UP, COLOR_DOWN)

# One hover box per day: the date as its header, then the five values
hover_ohlc = [
    f"Open {o:.2f}<br>High {h:.2f}<br>Low {lo:.2f}<br>Close {c:.2f}"
    for o, h, lo, c in zip(df[OPEN], df[HIGH], df[LOW], df[CLOSE], strict=True)
]
hover_volume = [f"Volume {v / 1e6:.2f}M" for v in df[VOLUME]]

# Price pane ~75% of the height, volume pane ~25%, both on one x-axis
fig = go.Figure()

fig.add_trace(
    go.Candlestick(
        x=df[DATE],
        open=df[OPEN],
        high=df[HIGH],
        low=df[LOW],
        close=df[CLOSE],
        increasing={"line": {"color": COLOR_UP, "width": 1}, "fillcolor": COLOR_UP},
        decreasing={"line": {"color": COLOR_DOWN, "width": 1}, "fillcolor": COLOR_DOWN},
        name="",
        hovertext=hover_ohlc,
        hoverinfo="text",
        showlegend=False,
    )
)

fig.add_trace(
    go.Bar(
        x=df[DATE],
        y=df[VOLUME],
        yaxis="y2",
        marker={"color": bar_colors, "line": {"width": 0}},
        name="",
        hovertext=hover_volume,
        hoverinfo="text",
        showlegend=False,
    )
)

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "candlestick-volume · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    hovermode="x unified",
    hoversubplots="axis",
    hoverlabel={"bgcolor": PAGE_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 12}},
    xaxis={"anchor": "y2", "rangeslider": {"visible": False}},
    yaxis={"domain": [0.2725, 1]},
    yaxis2={"domain": [0, 0.2425], "anchor": "x"},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    shapes=[
        # Axis line under the price pane
        {
            "type": "line",
            "xref": "x domain",
            "yref": "y domain",
            "x0": 0,
            "x1": 1,
            "y0": 0,
            "y1": 0,
            "line": {"color": INK_SOFT, "width": 1},
        }
    ],
)

# One vertical guide from the top of the price pane to the foot of the volume pane
fig.update_xaxes(
    showspikes=True,
    spikemode="across",
    spikesnap="data",
    spikecolor=INK_SOFT,
    spikethickness=1,
    spikedash="solid",
    hoverformat="%b %-d, %Y",
    tickfont={"size": 10, "color": INK_SOFT},
    gridcolor=GRID,
    gridwidth=1,
    linecolor=INK_SOFT,
    zerolinecolor=INK_SOFT,
    title={"text": DATE, "font": {"size": 12, "color": INK}},
)

fig.update_yaxes(
    tickfont={"size": 10, "color": INK_SOFT}, gridcolor=GRID, gridwidth=1, linecolor=INK_SOFT, zerolinecolor=INK_SOFT
)
fig.update_yaxes(
    title={"text": "Price ($)", "font": {"size": 12, "color": INK}},
    tickformat="$.0f",
    selector={"anchor": "x", "domain": [0.2725, 1]},
)
fig.update_yaxes(
    title={"text": VOLUME, "font": {"size": 12, "color": INK}}, tickformat=".2s", selector={"domain": [0, 0.2425]}
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
