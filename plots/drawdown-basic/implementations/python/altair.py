""" anyplot.ai
drawdown-basic: Drawdown Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: semantic roles use positions of the palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
REC_COLOR = IMPRINT_PALETTE[0]  # semantic: recovery / new high
MAX_DD_COLOR = IMPRINT_PALETTE[1]  # focal point: deepest drawdown
DD_COLOR = IMPRINT_PALETTE[4]  # semantic: loss / drawdown

# Constants
MIN_RECOVERY_DEPTH = -5.0  # a new high is marked only after a drawdown deeper than this (%)

# Columns: set these to your table's column names
DATE = "Date"  # role: date
PRICE = "ACME Corp closing price (USD)"  # role: price
DRAWDOWN = "Drawdown (%)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
returns = np.random.normal(0.0008, 0.008, 500)
returns[0:30] = np.random.normal(0.002, 0.007, 30)  # initial rally
returns[30:60] = np.random.normal(-0.007, 0.01, 30)  # first correction
returns[60:120] = np.random.normal(0.006, 0.007, 60)  # recovery to new highs
returns[150:200] = np.random.normal(-0.005, 0.01, 50)  # slow decline
returns[200:280] = np.random.normal(0.005, 0.007, 80)  # gradual recovery
returns[320:350] = np.random.normal(-0.006, 0.009, 30)  # sharp pullback
returns[350:430] = np.random.normal(0.0045, 0.007, 80)  # recovery to new highs
returns[455:500] = np.random.normal(-0.004, 0.008, 45)  # open drawdown at the end
df = pd.DataFrame({DATE: pd.date_range("2022-01-01", periods=500, freq="D"), PRICE: 100 * np.cumprod(1 + returns)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
df[DRAWDOWN] = (df[PRICE] / df[PRICE].cummax() - 1) * 100

# Max drawdown stats: depth, peak-to-trough duration, trough-to-new-high recovery
max_dd_idx = df[DRAWDOWN].idxmin()
max_dd_date = df.loc[max_dd_idx, DATE]
max_dd_value = df.loc[max_dd_idx, DRAWDOWN]
peak_date = df.loc[:max_dd_idx].loc[df[DRAWDOWN] == 0, DATE].iloc[-1]
dd_duration_days = (max_dd_date - peak_date).days
after_trough = df.loc[max_dd_idx + 1 :]
recovered = after_trough.loc[after_trough[DRAWDOWN] >= 0, DATE]
recovery_str = f"{(recovered.iloc[0] - max_dd_date).days}d" if not recovered.empty else "ongoing"

# Recovery points: first new high after a drawdown deeper than the threshold
is_new_high = (df[DRAWDOWN] >= 0) & (df[DRAWDOWN].shift(1) < 0)
episode_depth = df[DRAWDOWN].groupby((df[DRAWDOWN] == 0).cumsum()).cummin()
recovery_points = df.loc[is_new_high, [DATE, DRAWDOWN]].copy()
recovery_points["series"] = "New high"
recovery_points = recovery_points[episode_depth.shift(1).loc[recovery_points.index] < MIN_RECOVERY_DEPTH]
max_dd_df = pd.DataFrame(
    {DATE: [max_dd_date], DRAWDOWN: [max_dd_value], "label": [f"Max DD: {abs(max_dd_value):.1f}%"]}
)

title_str = "drawdown-basic · python · altair · anyplot.ai"
subtitle_str = f"ACME Corp (ACME) daily close  ·  Max Drawdown: {abs(max_dd_value):.1f}%  ·  Duration: {dd_duration_days}d  ·  Recovery: {recovery_str}"

x_enc = alt.X(DATE.translate(ESCAPE), type="temporal", title=DATE, axis=alt.Axis(format="%b %Y"))
y_enc = alt.Y(
    DRAWDOWN.translate(ESCAPE),
    type="quantitative",
    title=DRAWDOWN,
    scale=alt.Scale(domain=[df[DRAWDOWN].min() * 1.12, 0], nice=False),
)

area = alt.Chart(df).mark_area(opacity=0.45, color=DD_COLOR).encode(x=x_enc, y=y_enc)
dd_line = alt.Chart(df).mark_line(color=DD_COLOR, strokeWidth=2, strokeJoin="round").encode(x=x_enc, y=y_enc)
zero_rule = (
    alt.Chart(pd.DataFrame({"zero": [0]}))
    .mark_rule(strokeDash=[5, 4], strokeWidth=1.5, color=INK_SOFT)
    .encode(y=alt.Y("zero", type="quantitative"))
)
max_dd_point = (
    alt.Chart(max_dd_df)
    .mark_point(size=250, color=MAX_DD_COLOR, filled=True, opacity=1, stroke=INK, strokeWidth=1.5)
    .encode(x=x_enc, y=y_enc)
)
max_dd_label = (
    alt.Chart(max_dd_df)
    .mark_text(align="left", dx=12, dy=-8, fontSize=11, fontWeight="bold", color=INK)
    .encode(x=x_enc, y=y_enc, text=alt.Text("label", type="nominal"))
)
recovery_markers = (
    alt.Chart(recovery_points)
    .mark_point(shape="triangle-up", filled=True, size=150, opacity=1, stroke=PAGE_BG, strokeWidth=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            "series", type="nominal", title=None, scale=alt.Scale(range=[REC_COLOR]), legend=alt.Legend(orient="top")
        ),
        tooltip=[alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title="New high", format="%Y-%m-%d")],
    )
)

chart = (
    alt.layer(area, dd_line, zero_rule, max_dd_point, max_dd_label, recovery_markers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            color=INK,
            anchor="start",
            subtitle=subtitle_str,
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_axisX(grid=False)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save PNG and fit to the exact canvas target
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
