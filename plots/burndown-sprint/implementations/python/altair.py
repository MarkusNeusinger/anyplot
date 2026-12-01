"""anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os
import sys


# Prevent self-import: the script is named altair.py, which shadows the library
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _script_dir]

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the actual series, amber for the scope-change warning
BRAND = "#009E73"
ANYPLOT_AMBER = "#DDCC77"

# Constants
ACTUAL_NAME = "Actual Remaining"
IDEAL_NAME = "Ideal Burndown"
SERIES = "Series"
WEEKEND_FIRST_DAY = 5  # Monday = 0, so 5 and 6 are Saturday and Sunday

# Columns: set these to your table's column names
DAY = "Sprint Date"  # role: day
REMAINING = "Story Points Remaining"  # role: remaining
IDEAL = "Ideal Remaining"  # role: ideal
SCOPE_CHANGE = "Scope Change"  # role: scope_change

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# A 10-working-day sprint (Jan 6-17 2025) starting at 40 points; +8 points of scope added on Jan 9.
days = pd.date_range("2025-01-06", "2025-01-17", freq="D")
remaining = [40, 36, 30, 36, 29, 29, 29, 22, 15, 9, 4, 0]
scope_change = [0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 0]
df = pd.DataFrame(
    {
        DAY: days,
        REMAINING: remaining,
        IDEAL: [remaining[0] * (1 - i / (len(days) - 1)) for i in range(len(days))],
        SCOPE_CHANGE: scope_change,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
day_f, remaining_f, series_f = DAY.translate(ESCAPE), REMAINING.translate(ESCAPE), SERIES.translate(ESCAPE)

actual = df[[DAY, REMAINING]].copy()
actual[SERIES] = ACTUAL_NAME
ideal = df[[DAY, IDEAL]].rename(columns={IDEAL: REMAINING})
ideal[SERIES] = IDEAL_NAME
long = pd.concat([actual, ideal], ignore_index=True)
top = df[[REMAINING, IDEAL]].max().max() * 1.15

# Weekend bands: each run of non-working days, from its first day to the end of its last day
is_weekend = df[DAY].dt.day_of_week >= WEEKEND_FIRST_DAY
runs = (is_weekend != is_weekend.shift()).cumsum()[is_weekend]
weekend_bands = df.loc[is_weekend].groupby(runs)[DAY].agg(start="min", end="max").reset_index(drop=True)
weekend_bands["end"] += pd.Timedelta(days=1)

# Ahead/behind: the days with the widest gap below and above the ideal line
gap = df[REMAINING] - df[IDEAL]
ahead_df = df.loc[[gap.idxmin()]].assign(label="↓ Ahead") if gap.min() < 0 else df.iloc[0:0].assign(label="")
behind_df = df.loc[[gap.idxmax()]].assign(label="↑ Behind") if gap.max() > 0 else df.iloc[0:0].assign(label="")
scope_df = df.loc[df[SCOPE_CHANGE] != 0].assign(label=lambda d: d[SCOPE_CHANGE].map(lambda v: f"{v:+g} pts"))

color_scale = alt.Scale(domain=[ACTUAL_NAME, IDEAL_NAME], range=[BRAND, INK_SOFT])
series_legend = alt.Legend(title=None, symbolType="stroke", symbolStrokeWidth=3, labelFontSize=11)
x_enc = alt.X(day_f, type="temporal", title=DAY, axis=alt.Axis(format="%b %d", labelAngle=-35, tickCount="day"))
y_enc = alt.Y(remaining_f, type="quantitative", title=REMAINING, scale=alt.Scale(domain=[0, top]))

weekend_layer = alt.Chart(weekend_bands).mark_rect(opacity=0.12, color=INK_MUTED).encode(x="start:T", x2="end:T")

ideal_layer = (
    alt.Chart(long[long[SERIES] == IDEAL_NAME])
    .mark_line(strokeDash=[10, 5], strokeWidth=2)
    .encode(x=x_enc, y=y_enc, color=alt.Color(series_f, type="nominal", scale=color_scale, legend=series_legend))
)

actual_layer = (
    alt.Chart(long[long[SERIES] == ACTUAL_NAME])
    .mark_line(interpolate="step-after", strokeWidth=4)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(series_f, type="nominal", scale=color_scale, legend=series_legend),
        tooltip=[
            alt.Tooltip(day_f, type="temporal", title=DAY, format="%b %d"),
            alt.Tooltip(remaining_f, type="quantitative", title=REMAINING),
        ],
    )
)

scope_rule = (
    alt.Chart(scope_df)
    .mark_rule(strokeDash=[6, 3], strokeWidth=2, color=ANYPLOT_AMBER)
    .encode(x=alt.X(day_f, type="temporal"))
)
scope_label = (
    alt.Chart(scope_df)
    .mark_text(align="left", dx=6, baseline="top", color=ANYPLOT_AMBER, fontSize=12, fontWeight="bold")
    .encode(x=alt.X(day_f, type="temporal"), y=alt.value(30), text="label:N")
)

ahead_annotation = (
    alt.Chart(ahead_df)
    .mark_text(align="center", baseline="top", dy=8, fontSize=11, color=BRAND, fontStyle="italic")
    .encode(x=alt.X(day_f, type="temporal"), y=alt.Y(remaining_f, type="quantitative"), text="label:N")
)
behind_annotation = (
    alt.Chart(behind_df)
    .mark_text(align="center", baseline="bottom", dy=-8, fontSize=11, color=INK_MUTED, fontStyle="italic")
    .encode(x=alt.X(day_f, type="temporal"), y=alt.Y(remaining_f, type="quantitative"), text="label:N")
)

chart = (
    alt.layer(weekend_layer, ideal_layer, actual_layer, scope_rule, scope_label, ahead_annotation, behind_annotation)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="burndown-sprint · python · altair · anyplot.ai", fontSize=16, color=INK, anchor="start", offset=10
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axisX(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_axisY(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        labelFontSize=11,
        orient="top-right",
        padding=8,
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
