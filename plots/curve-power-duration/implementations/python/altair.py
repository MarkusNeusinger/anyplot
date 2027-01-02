""" anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import sys


# This file is named altair.py; pop its directory so `import altair` finds
# the installed package rather than this script.
if sys.path and sys.path[0]:
    sys.path.pop(0)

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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first series #009E73 (empirical curve), second #C475FD (model)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: reference durations the spec names, and the readable tick labels of the time axis
REFERENCE_S = {5: "5 s", 60: "1 min", 300: "5 min", 1200: "20 min"}
TICK_LABELS = {1: "1 s", 5: "5 s", 30: "30 s", 60: "1 min", 300: "5 min", 1200: "20 min", 3600: "1 h", 18000: "5 h"}

# Columns: set these to your table's column names
DURATION = "Duration (s)"  # role: duration_s
POWER = "Mean-maximal power (W)"  # role: power_w
MODEL_POWER = "CP model power (W)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("power.csv")
# Synthetic well-trained cyclist: CP = 280 W, W' = 20,000 J. The measured curve falls from the
# 1 s sprint peak, interpolated on a log time axis between anchor efforts. The simple model
# P = CP + W'/t diverges at 1 s, so it is only given from 1 min onward, where it applies.
np.random.seed(42)
cp, w_prime = 280, 20000
anchor_s = np.array([1, 5, 30, 60, 120, 300, 1200, 18000])
anchor_w = np.array([1100, 920, 720, 560, 435, 342, 296, 270])
durations = np.logspace(0, np.log10(18000), 50)  # 1 s to 5 h, log-spaced
power = np.interp(np.log(durations), np.log(anchor_s), anchor_w)
power = power - np.abs(np.random.normal(0, 0.004 * power))
power = np.minimum.accumulate(power)  # mean-maximal power never rises with duration
model = np.where(durations >= 60, cp + w_prime / durations, np.nan)
df = pd.DataFrame({DURATION: durations, POWER: power, MODEL_POWER: model})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SERIES = [POWER, MODEL_POWER]
asymptote = df[MODEL_POWER].min()  # CP: the model's long-duration limit
x_lo, x_hi = df[DURATION].min(), df[DURATION].max()
y_lo, y_hi = df[SERIES].min().min() * 0.8, df[SERIES].max().max() * 1.1
label_expr = " : ".join(f"datum.value === {v} ? '{t}'" for v, t in TICK_LABELS.items()) + " : ''"

ref_df = pd.DataFrame({"t": list(REFERENCE_S), "label": list(REFERENCE_S.values())})
cp_df = pd.DataFrame({"y": [asymptote], "x": [x_hi * 0.8], "text": [f"CP ≈ {round(asymptote, -1):.0f} W"]})

base = (
    alt.Chart(df)
    .transform_fold(SERIES, as_=["series", "watts"])
    .transform_filter("isValid(datum.watts)")
    .encode(
        x=alt.X(
            DURATION.translate(ESCAPE),
            type="quantitative",
            title="Duration",
            scale=alt.Scale(type="log", domain=[x_lo, x_hi], nice=False),
            axis=alt.Axis(values=list(TICK_LABELS), labelExpr=label_expr, grid=False),
        ),
        y=alt.Y(
            "watts:Q",
            title="Power (W)",
            scale=alt.Scale(domain=[y_lo, y_hi], clamp=True, nice=False),
            axis=alt.Axis(grid=True),
        ),
        color=alt.Color(
            "series:N",
            title=None,
            sort=None,
            scale=alt.Scale(domain=SERIES, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="top-right", symbolType="stroke", symbolStrokeWidth=3, symbolSize=300),
        ),
        strokeDash=alt.StrokeDash(
            "series:N", sort=None, scale=alt.Scale(domain=SERIES, range=[[1, 0], [12, 4]]), legend=None
        ),
        tooltip=[
            alt.Tooltip(DURATION.translate(ESCAPE), title=DURATION, format=".0f"),
            alt.Tooltip("watts:Q", title="Power (W)", format=".0f"),
            alt.Tooltip("series:N", title="Series"),
        ],
    )
)

# Model line is drawn after the empirical layers so it stays visible where the two coincide
empirical = base.transform_filter(alt.datum.series == POWER).mark_line(strokeWidth=2)
model_line = base.transform_filter(alt.datum.series == MODEL_POWER).mark_line(strokeWidth=3)
points = base.transform_filter(alt.datum.series == POWER).mark_point(size=40, filled=True, opacity=0.9)

cp_rule = alt.Chart(cp_df).mark_rule(color=INK_SOFT, strokeWidth=1, strokeDash=[5, 5]).encode(y="y:Q")
cp_label = (
    alt.Chart(cp_df)
    .mark_text(align="right", baseline="bottom", dy=-4, fontSize=10, color=INK_MUTED)
    .encode(x="x:Q", y="y:Q", text="text:N")
)
ref_rules = alt.Chart(ref_df).mark_rule(color=INK_MUTED, strokeWidth=1, strokeDash=[3, 3]).encode(x="t:Q")
ref_labels = (
    alt.Chart(ref_df)
    .mark_text(baseline="top", align="left", dx=5, fontSize=10, color=INK_MUTED)
    .encode(x="t:Q", text="label:N", y=alt.value(6))
)

chart = (
    alt.layer(empirical, points, model_line, cp_rule, cp_label, ref_rules, ref_labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("curve-power-duration · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        domainOpacity=0,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=PAGE_BG, labelColor=INK_SOFT, titleColor=INK, labelFontSize=10, padding=6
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
