"""anyplot.ai
indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic exception: finance convention maps up/bullish to green and down/bearish to red
BULLISH_COLOR = IMPRINT_PALETTE[0]
BEARISH_COLOR = IMPRINT_PALETTE[4]

# Constants: standard Ichimoku parameters and the five lines (Imprint positions 2, 3, 4, 6, 7)
TENKAN_PERIOD, KIJUN_PERIOD, SENKOU_B_PERIOD = 9, 26, 52
SHIFT = KIJUN_PERIOD  # Senkou spans run this many periods ahead, Chikou this many behind
LINE_COLORS = {
    "Tenkan-sen (9)": IMPRINT_PALETTE[1],
    "Kijun-sen (26)": IMPRINT_PALETTE[2],
    "Chikou Span": IMPRINT_PALETTE[3],
    "Senkou Span A": IMPRINT_PALETTE[5],
    "Senkou Span B": IMPRINT_PALETTE[6],
}
LINE_DASHES = [[1, 0], [8, 4], [4, 3], [1, 0], [1, 0]]


def midpoint(high, low, window):
    return (high.rolling(window).max() + low.rolling(window).min()) / 2


# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open"  # role: open
HIGH = "High"  # role: high
LOW = "Low"  # role: low
CLOSE = "Close"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# 200 business days of simulated OHLC with engineered trend phases
np.random.seed(42)
n_days = 200
dates = pd.date_range("2024-01-01", periods=n_days, freq="B")

returns = np.random.normal(0.001, 0.018, n_days)
returns[40:70] += 0.004  # uptrend
returns[100:130] -= 0.005  # downtrend
returns[150:180] += 0.003  # recovery
price = 150 * np.cumprod(1 + returns)

open_prices = np.empty(n_days)
high_prices = np.empty(n_days)
low_prices = np.empty(n_days)
close_prices = price.copy()

open_prices[0] = 150.0
for i in range(1, n_days):
    open_prices[i] = close_prices[i - 1] + np.random.uniform(-0.5, 0.5)

for i in range(n_days):
    spread = np.random.uniform(1, 4)
    high_prices[i] = max(open_prices[i], close_prices[i]) + np.random.uniform(0.5, spread)
    low_prices[i] = min(open_prices[i], close_prices[i]) - np.random.uniform(0.5, spread)

df = pd.DataFrame(
    {
        DATE: dates,
        OPEN: np.round(open_prices, 2),
        HIGH: np.round(high_prices, 2),
        LOW: np.round(low_prices, 2),
        CLOSE: np.round(close_prices, 2),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
PRICE_AXIS = "Price ($)"
VALUE, COMPONENT, DIRECTION = "Value", "Component", "Direction"
SPAN_A, SPAN_B, CLOUD = "Senkou Span A", "Senkou Span B", "Cloud"

n = len(df)
tenkan = midpoint(df[HIGH], df[LOW], TENKAN_PERIOD)
kijun = midpoint(df[HIGH], df[LOW], KIJUN_PERIOD)
span_a = (tenkan + kijun) / 2
span_b = midpoint(df[HIGH], df[LOW], SENKOU_B_PERIOD)

# Senkou spans shifted into the future, Chikou span shifted into the past
future_dates = pd.date_range(start=df[DATE].iloc[-1] + pd.tseries.offsets.BDay(1), periods=SHIFT, freq="B")
all_dates = pd.DatetimeIndex(df[DATE]).append(future_dates)
senkou_df = pd.DataFrame({DATE: all_dates[SHIFT : SHIFT + n], SPAN_A: span_a.values, SPAN_B: span_b.values}).dropna()
senkou_df[CLOUD] = np.where(senkou_df[SPAN_A] >= senkou_df[SPAN_B], "Bullish", "Bearish")
chikou_df = pd.DataFrame({DATE: df[DATE].iloc[:-SHIFT].values, "Chikou": df[CLOSE].iloc[SHIFT:].values})

# Display from the first period with a complete 52-period lookback
first = min(SENKOU_B_PERIOD, n // 2)
candles = df.iloc[first:].copy()
candles[DIRECTION] = np.where(candles[CLOSE] >= candles[OPEN], "Bullish", "Bearish")
chikou_df = chikou_df[chikou_df[DATE] >= candles[DATE].min()]

# Axis domains from the data
visible = pd.concat([candles[[HIGH, LOW]].stack(), senkou_df[[SPAN_A, SPAN_B]].stack()])
y_min, y_max = visible.min() * 0.98, visible.max() * 1.02
y_range = y_max - y_min
y_scale = alt.Scale(domain=[y_min, y_max])
x_scale = alt.Scale(domain=[candles[DATE].min(), all_dates[SHIFT + n - 1]])

x_enc = alt.X(
    DATE.translate(ESCAPE),
    type="temporal",
    title=DATE,
    scale=x_scale,
    axis=alt.Axis(format="%b '%y", labelAngle=-30, tickCount="month"),
)


def y_enc(field, title=PRICE_AXIS):
    return alt.Y(field.translate(ESCAPE), type="quantitative", title=title, scale=y_scale)


# Kumo cloud: green where Span A is above Span B, red where Span B is above
def cloud_layer(kind, color):
    # Rows of the other kind are None, so Vega-Lite breaks the area there instead of bridging the gap
    own = senkou_df[CLOUD] == kind
    frame = senkou_df.copy()
    frame[[SPAN_A, SPAN_B]] = senkou_df[[SPAN_A, SPAN_B]].where(own, None)
    return (
        alt.Chart(frame)
        .mark_area(opacity=0.28)
        .encode(x=x_enc, y=y_enc(SPAN_A, PRICE_AXIS), y2=alt.Y2(SPAN_B.translate(ESCAPE)), color=alt.value(color))
    )


cloud_layers = [cloud_layer("Bullish", BULLISH_COLOR), cloud_layer("Bearish", BEARISH_COLOR)]

# Candlesticks
candle_color = alt.Color(
    DIRECTION,
    type="nominal",
    scale=alt.Scale(domain=["Bullish", "Bearish"], range=[BULLISH_COLOR, BEARISH_COLOR]),
    legend=None,
)
wicks = (
    alt.Chart(candles)
    .mark_rule(strokeWidth=1.1)
    .encode(x=x_enc, y=y_enc(LOW), y2=alt.Y2(HIGH.translate(ESCAPE)), color=candle_color)
)
bodies = (
    alt.Chart(candles)
    .mark_bar(size=3)
    .encode(
        x=x_enc,
        y=y_enc(OPEN),
        y2=alt.Y2(CLOSE.translate(ESCAPE)),
        color=candle_color,
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%b %d, %Y"),
            alt.Tooltip(OPEN.translate(ESCAPE), type="quantitative", title=OPEN, format="$.2f"),
            alt.Tooltip(HIGH.translate(ESCAPE), type="quantitative", title=HIGH, format="$.2f"),
            alt.Tooltip(LOW.translate(ESCAPE), type="quantitative", title=LOW, format="$.2f"),
            alt.Tooltip(CLOSE.translate(ESCAPE), type="quantitative", title=CLOSE, format="$.2f"),
        ],
    )
)

# Indicator lines in long format, so the legend builds itself
line_frames = {
    "Tenkan-sen (9)": pd.DataFrame({DATE: candles[DATE], VALUE: tenkan.iloc[first:]}),
    "Kijun-sen (26)": pd.DataFrame({DATE: candles[DATE], VALUE: kijun.iloc[first:]}),
    "Chikou Span": chikou_df.rename(columns={"Chikou": VALUE}),
    "Senkou Span A": senkou_df[[DATE, SPAN_A]].rename(columns={SPAN_A: VALUE}),
    "Senkou Span B": senkou_df[[DATE, SPAN_B]].rename(columns={SPAN_B: VALUE}),
}
indicator_df = pd.concat(line_frames, names=[COMPONENT, None]).reset_index(level=0).reset_index(drop=True)
color_scale = alt.Scale(domain=list(LINE_COLORS), range=list(LINE_COLORS.values()))
dash_scale = alt.Scale(domain=list(LINE_COLORS), range=LINE_DASHES)

nearest = alt.selection_point(nearest=True, on="pointerover", fields=[DATE], empty=False)

indicator_lines = (
    alt.Chart(indicator_df)
    .mark_line(strokeWidth=2.0, interpolate="monotone")
    .encode(
        x=x_enc,
        y=y_enc(VALUE),
        color=alt.Color(
            COMPONENT,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title="Ichimoku Components",
                titleFontSize=12,
                titleFontWeight="bold",
                labelFontSize=11,
                orient="none",
                legendX=230,
                legendY=10,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
                padding=8,
                cornerRadius=4,
                symbolStrokeWidth=2.5,
                symbolSize=140,
                titlePadding=4,
            ),
        ),
        strokeDash=alt.StrokeDash(COMPONENT, type="nominal", scale=dash_scale, legend=None),
        opacity=alt.value(0.9),
    )
)

# Interactive crosshair
crosshair_rule = (
    alt.Chart(indicator_df)
    .mark_rule(color=INK_MUTED, strokeWidth=0.8, strokeDash=[3, 3])
    .encode(
        x=alt.X(DATE.translate(ESCAPE), type="temporal", title=DATE),
        opacity=alt.condition(nearest, alt.value(0.7), alt.value(0)),
    )
    .add_params(nearest)
)
crosshair_dots = (
    alt.Chart(indicator_df)
    .mark_point(size=60, filled=True)
    .encode(
        x=alt.X(DATE.translate(ESCAPE), type="temporal", title=DATE),
        y=y_enc(VALUE),
        color=alt.Color(COMPONENT, type="nominal", scale=color_scale, legend=None),
        opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%b %d, %Y"),
            alt.Tooltip(COMPONENT, type="nominal", title="Line"),
            alt.Tooltip(VALUE, type="quantitative", title="Price", format="$.2f"),
        ],
    )
)

# First Tenkan/Kijun crossover of each direction, labelled clear of the candles
tk_diff = (tenkan - kijun).iloc[first:]
crossed_up = (tk_diff.shift(1) < 0) & (tk_diff >= 0)
crossed_down = (tk_diff.shift(1) >= 0) & (tk_diff < 0)
annotation_layers = []
for crossed, label, color, anchor, lift, align in (
    (crossed_up, "▲ TK Cross", BULLISH_COLOR, HIGH, 0.4, "left"),
    (crossed_down, "▼ TK Cross", BEARISH_COLOR, HIGH, 0.09, "center"),
):
    if crossed.any():
        row = candles.loc[crossed.idxmax()]
        mark_df = pd.DataFrame({DATE: [row[DATE]], VALUE: [row[anchor] + y_range * lift], "Label": [label]})
        annotation_layers.append(
            alt.Chart(mark_df)
            .mark_text(align=align, dx=4 if align == "left" else 0, fontSize=11, fontWeight="bold")
            .encode(x=x_enc, y=y_enc(VALUE), text=alt.Text("Label", type="nominal"), color=alt.value(color))
        )

# Title: 49 characters, below the 67-character baseline, so no scaling
title_str = "indicator-ichimoku · python · altair · anyplot.ai"

chart = (
    alt.layer(*cloud_layers, wicks, bodies, indicator_lines, crosshair_rule, crosshair_dots, *annotation_layers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            anchor="middle",
            font="sans-serif",
            color=INK,
            subtitle="Ichimoku Kinko Hyo (9, 26, 52) — Tenkan / Kijun / Kumo / Chikou",
            subtitleFontSize=11,
            subtitleColor=INK_MUTED,
            subtitlePadding=4,
        ),
    )
    .resolve_scale(color="independent", strokeDash="independent")
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        gridOpacity=0.12,
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
