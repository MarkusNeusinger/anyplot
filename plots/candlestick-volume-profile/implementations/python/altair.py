"""anyplot.ai
candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: up candles green, down candles matte red (finance semantics), profile blue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
UP_COLOR = IMPRINT_PALETTE[0]
DOWN_COLOR = IMPRINT_PALETTE[4]
PROFILE_COLOR = IMPRINT_PALETTE[2]

# Constants
N_BINS = 30  # equal-height price bins from the lowest low to the highest high
VALUE_AREA_SHARE = 0.70  # the value area grows until it holds this share of the volume

# Columns: set these to your table's column names
DATE = "Date"  # role: date
OPEN = "Open (GBP)"  # role: open
HIGH = "High (GBP)"  # role: high
LOW = "Low (GBP)"  # role: low
CLOSE = "Close (GBP)"  # role: close
VOLUME = "Volume (shares)"  # role: volume

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
# An invented listed auction house: a climb, a sideways stretch, then a sharp re-rating
np.random.seed(42)
dates = pd.bdate_range("2024-02-05", periods=96)
drift = np.concatenate([np.full(30, 0.35), np.full(40, 0.0), np.full(8, 1.6), np.full(18, -0.15)])
noise = np.concatenate([np.full(30, 0.9), np.full(40, 0.6), np.full(8, 1.4), np.full(18, 1.0)])
closes = 84 + np.cumsum(drift + np.random.normal(0, 1, 96) * noise)
opens = np.concatenate([[83.6], closes[:-1] + np.random.normal(0, 0.35, 95)])
highs = np.maximum(opens, closes) + np.random.gamma(2.0, 0.35, 96) * noise
lows = np.minimum(opens, closes) - np.random.gamma(2.0, 0.35, 96) * noise
volumes = np.random.lognormal(np.log(420_000), 0.3, 96) * np.where(np.abs(drift) > 1, 2.6, 1.0)
df = pd.DataFrame(
    {
        DATE: dates,
        OPEN: opens.round(2),
        HIGH: highs.round(2),
        LOW: lows.round(2),
        CLOSE: closes.round(2),
        VOLUME: volumes.round(-2),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
unit = CLOSE[CLOSE.find("(") + 1 : CLOSE.rfind(")")] if "(" in CLOSE else ""

# Volume by price: each day's volume spread evenly from its low to its high, split by overlap
rows = df.dropna(subset=[HIGH, LOW, VOLUME])
low_px, high_px, day_vol = (rows[c].to_numpy(float) for c in (LOW, HIGH, VOLUME))
edges = np.linspace(low_px.min(), high_px.max(), N_BINS + 1)
span = high_px - low_px
overlap = np.clip(np.minimum(high_px[:, None], edges[1:]) - np.maximum(low_px[:, None], edges[:-1]), 0, None)
share = np.divide(overlap, span[:, None], out=np.zeros_like(overlap), where=span[:, None] > 0)
flat_bin = np.clip(np.searchsorted(edges, low_px, side="right") - 1, 0, N_BINS - 1)
share[span == 0, flat_bin[span == 0]] = 1.0
bin_volume = (share * day_vol[:, None]).sum(axis=0)
mids = (edges[:-1] + edges[1:]) / 2

# Point of control: the largest bin; a tie goes to the bin nearer the middle of the range, then the lower
range_mid = (edges[0] + edges[-1]) / 2
poc = min(np.flatnonzero(bin_volume == bin_volume.max()), key=lambda i: (abs(mids[i] - range_mid), i))

# Value area: grow from the POC by the larger neighbour until it holds VALUE_AREA_SHARE of the volume;
# on equal volume the neighbour whose middle is closer to the POC wins, and on equal distance the one above
lo_i = hi_i = poc
while bin_volume[lo_i : hi_i + 1].sum() < VALUE_AREA_SHARE * bin_volume.sum():
    below = bin_volume[lo_i - 1] if lo_i > 0 else -1.0
    above = bin_volume[hi_i + 1] if hi_i < N_BINS - 1 else -1.0
    below_gap = mids[poc] - mids[lo_i - 1] if lo_i > 0 else np.inf
    above_gap = mids[hi_i + 1] - mids[poc] if hi_i < N_BINS - 1 else np.inf
    if above > below or (above == below and above_gap <= below_gap):
        hi_i += 1
    else:
        lo_i -= 1
va_pct = 100 * bin_volume[lo_i : hi_i + 1].sum() / bin_volume.sum()

va_label = f"Value area · {va_pct:.1f} % of volume"
zone_labels = ["Point of control", va_label, "Outside value area"]
zone = np.where(np.arange(N_BINS) == poc, zone_labels[0], zone_labels[2]).astype(object)
zone[(np.arange(N_BINS) >= lo_i) & (np.arange(N_BINS) <= hi_i) & (np.arange(N_BINS) != poc)] = zone_labels[1]
profile = pd.DataFrame({"bin_low": edges[:-1], "bin_high": edges[1:], "volume": bin_volume, "zero": 0.0, "zone": zone})

up_label, down_label = "Up day (close ≥ open)", "Down day (close < open)"
# Candle bodies span 0.8 of the median step between days, so they stay narrower than a day and wider than a wick
half_body = pd.Series(df[DATE]).diff().median() * 0.4 if len(df) > 1 else pd.Timedelta(hours=10)
candles = df.assign(
    direction=np.where(df[CLOSE] >= df[OPEN], up_label, down_label),
    body_start=df[DATE] - half_body,
    body_end=df[DATE] + half_body,
)
flat_days = candles[candles[OPEN] == candles[CLOSE]]

# Price axis fits the candles; the date axis leaves a margin on the right for the POC label
price_pad = (edges[-1] - edges[0]) * 0.04
price_scale = alt.Scale(domain=[edges[0] - price_pad, edges[-1] + price_pad], zero=False, nice=False)
first_day, last_day = df[DATE].min(), df[DATE].max()
date_end = last_day + (last_day - first_day) * 0.18
date_scale = alt.Scale(
    domain=[alt.DateTime(year=d.year, month=d.month, date=d.day) for d in (first_day - pd.Timedelta(days=2), date_end)]
)
date_x = alt.X(DATE.translate(ESCAPE), type="temporal", title=DATE, scale=date_scale, axis=alt.Axis(format="%d %b"))
price_title = f"Share price ({unit})" if unit else "Share price"

# One legend for tone and outline, so each key matches its bar
profile_legend = alt.Legend(
    title="Volume profile", symbolType="square", symbolFillColor=PROFILE_COLOR, symbolSize=260, orient="right"
)

# Volume profile: translucent bars behind the candles, longest bar about 30 % of the plot width
bars = (
    alt.Chart(profile)
    .mark_bar(color=PROFILE_COLOR)
    .encode(
        x=alt.X(
            "zero",
            type="quantitative",
            scale=alt.Scale(domain=[0, bin_volume.max() / 0.30]),
            axis=alt.Axis(orient="top", title=f"{VOLUME} traded at each price", format="~s", tickCount=4, grid=False),
        ),
        x2="volume",
        y=alt.Y("bin_low", type="quantitative", scale=price_scale, title=price_title),
        y2="bin_high",
        opacity=alt.Opacity(
            "zone", type="nominal", scale=alt.Scale(domain=zone_labels, range=[1.0, 0.45, 0.18]), legend=profile_legend
        ),
        stroke=alt.Stroke(
            "zone",
            type="nominal",
            scale=alt.Scale(domain=zone_labels, range=[INK, PAGE_BG, PAGE_BG]),
            legend=profile_legend,
        ),
        strokeWidth=alt.StrokeWidth(
            "zone", type="nominal", scale=alt.Scale(domain=zone_labels, range=[1.6, 0.6, 0.6]), legend=profile_legend
        ),
        tooltip=[
            alt.Tooltip("bin_low", type="quantitative", title=f"Bin from ({unit})", format=".2f"),
            alt.Tooltip("bin_high", type="quantitative", title=f"Bin to ({unit})", format=".2f"),
            alt.Tooltip("volume", type="quantitative", title=VOLUME, format=",.0f"),
        ],
    )
)
# Candles: wick from low to high, body from open to close
candle_scale = alt.Scale(domain=[up_label, down_label], range=[UP_COLOR, DOWN_COLOR])
candle_color = alt.Color(
    "direction",
    type="nominal",
    title="Candles",
    scale=candle_scale,
    legend=alt.Legend(orient="right", symbolType="square", symbolSize=260),
)
candle_tooltip = [
    alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%Y-%m-%d"),
    *(alt.Tooltip(c.translate(ESCAPE), type="quantitative", title=c, format=".2f") for c in (OPEN, HIGH, LOW, CLOSE)),
    alt.Tooltip(VOLUME.translate(ESCAPE), type="quantitative", title=VOLUME, format=",.0f"),
]
wicks = (
    alt.Chart(candles)
    .mark_rule(strokeWidth=1)
    .encode(
        x=date_x,
        y=alt.Y(LOW.translate(ESCAPE), type="quantitative", scale=price_scale, title=price_title),
        y2=HIGH.translate(ESCAPE),
        color=candle_color,
        tooltip=candle_tooltip,
    )
)
body_x = alt.X("body_start", type="temporal", title=DATE, scale=date_scale, axis=alt.Axis(format="%d %b"))
bodies = (
    alt.Chart(candles)
    .mark_bar()
    .encode(
        x=body_x,
        x2="body_end",
        y=alt.Y(OPEN.translate(ESCAPE), type="quantitative", scale=price_scale),
        y2=CLOSE.translate(ESCAPE),
        color=candle_color,
        tooltip=candle_tooltip,
    )
)
# A body that collapsed to a line (open equals close) is drawn as a short line in its candle's color
flat_bodies = (
    alt.Chart(flat_days)
    .mark_rule(strokeWidth=1.6)
    .encode(
        x=body_x,
        x2="body_end",
        y=alt.Y(OPEN.translate(ESCAPE), type="quantitative", scale=price_scale),
        color=alt.Color("direction", type="nominal", scale=candle_scale, legend=None),
        tooltip=candle_tooltip,
    )
)

# Point of control: a line at the middle of its bin across the candles, labeled in the right margin
poc_frame = pd.DataFrame({DATE: [date_end], "price": [mids[poc]], "label": [f"POC {mids[poc]:.2f} {unit}".strip()]})
poc_line = (
    alt.Chart(poc_frame)
    .mark_rule(color=INK, strokeWidth=1.6, strokeDash=[7, 4])
    .encode(y=alt.Y("price", type="quantitative", scale=price_scale))
)
poc_text = (
    alt.Chart(poc_frame)
    .mark_text(align="right", baseline="bottom", dx=-4, dy=-5, fontSize=12, fontWeight="bold", color=INK)
    .encode(x=date_x, y=alt.Y("price", type="quantitative", scale=price_scale), text="label")
)

title = "candlestick-volume-profile · python · altair · anyplot.ai"
chart = (
    alt.layer(bars, alt.layer(wicks, bodies, flat_bodies, poc_line, poc_text))
    .resolve_scale(x="independent", color="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), anchor="start", offset=12),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_axisX(grid=False)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=8,
        cornerRadius=3,
        labelLimit=260,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
