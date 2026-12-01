""" anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os
import sys


# Remove script directory from sys.path to avoid importing local altair.py
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic assignment for the PMC metrics (Imprint positions)
COLOR_CTL = IMPRINT_PALETTE[2]  # blue: fitness, chronic, smooth
COLOR_ATL = IMPRINT_PALETTE[1]  # lavender: fatigue, acute, volatile
COLOR_TSB_POS = IMPRINT_PALETTE[0]  # brand green: positive form, fresh
COLOR_TSB_NEG = IMPRINT_PALETTE[4]  # matte red: negative form, fatigued
COLOR_TSS = INK_MUTED  # muted neutral: raw daily load

# Constants
TSB_BASELINE = 0  # form is zero when fitness equals fatigue
CTL_DAYS = 42  # time constant of fitness
ATL_DAYS = 7  # time constant of fatigue

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: ctl
ATL = "Fatigue (ATL)"  # role: atl
TSB = "Form (TSB)"  # role: tsb

# Data: replace this block with your own table, for example df = pd.read_csv("pmc.csv")
rng = np.random.default_rng(42)
n_days = 180
dates = pd.date_range("2025-01-06", periods=n_days, freq="D")

# Daily TSS: weekly structure inside a 3-week build + 1-week recovery mesocycle
tss_raw = np.zeros(n_days)
for i in range(n_days):
    week = i // 7
    day_of_week = i % 7
    base = 40 if week % 4 == 3 else 70 + min(week, 12) * 2.0
    if day_of_week == 5:  # Saturday long workout
        base *= 1.9
    elif day_of_week == 6:  # Sunday easy or rest
        base *= 0.2
    elif day_of_week == 2:  # Wednesday quality session
        base *= 1.3
    tss_raw[i] = max(0.0, rng.normal(base, base * 0.18))

# Exponentially weighted CTL and ATL, started at a trained athlete's values
alpha_ctl = 1 - np.exp(-1 / CTL_DAYS)
alpha_atl = 1 - np.exp(-1 / ATL_DAYS)
ctl = np.zeros(n_days)
atl = np.zeros(n_days)
tsb = np.zeros(n_days)
ctl[0], atl[0] = 52.0, 58.0
tsb[0] = ctl[0] - atl[0]
for i in range(1, n_days):
    ctl[i] = ctl[i - 1] + alpha_ctl * (tss_raw[i] - ctl[i - 1])
    atl[i] = atl[i - 1] + alpha_atl * (tss_raw[i] - atl[i - 1])
    tsb[i] = ctl[i - 1] - atl[i - 1]  # previous-day values, the PMC convention

df = pd.DataFrame({DATE: dates, TSS: tss_raw, CTL: ctl, ATL: atl, TSB: tsb})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SERIES = "Series"
LOAD = "Load / Form"
FORM_SIGN = "Form sign"
FORM_POS = f"{TSB} above zero"
FORM_NEG = f"{TSB} below zero"

date_field = DATE.translate(ESCAPE)
axis_style = {"labelFontSize": 11, "titleFontSize": 13, "titleColor": INK, "labelColor": INK_SOFT}
legend_style = {"labelFontSize": 11, "titleFontSize": 12, "titlePadding": 6, "padding": 8}

# TSB as two filled areas anchored at the baseline, split at zero
form_pos = df[[DATE]].copy()
form_pos[TSB] = df[TSB].clip(lower=TSB_BASELINE)
form_pos[FORM_SIGN] = FORM_POS
form_neg = df[[DATE]].copy()
form_neg[TSB] = df[TSB].clip(upper=TSB_BASELINE)
form_neg[FORM_SIGN] = FORM_NEG
df_form = pd.concat([form_pos, form_neg], ignore_index=True)
tsb_areas = (
    alt.Chart(df_form)
    .mark_area(fillOpacity=0.45, line=False)
    .encode(
        x=alt.X(date_field, type="temporal", axis=None),
        y=alt.Y(TSB.translate(ESCAPE), type="quantitative", title=LOAD),
        y2=alt.Y2(datum=TSB_BASELINE),
        fill=alt.Fill(
            FORM_SIGN,
            type="nominal",
            title=TSB,
            sort=None,
            scale=alt.Scale(domain=[FORM_POS, FORM_NEG], range=[COLOR_TSB_POS, COLOR_TSB_NEG]),
            legend=alt.Legend(orient="right", symbolType="square", symbolSize=260, symbolOpacity=0.55, **legend_style),
        ),
        detail=FORM_SIGN,
    )
)

tsb_zero = (
    alt.Chart(pd.DataFrame({TSB: [TSB_BASELINE]}))
    .mark_rule(color=INK_SOFT, strokeWidth=1.2, strokeDash=[5, 3], opacity=0.7)
    .encode(y=alt.Y(TSB.translate(ESCAPE), type="quantitative"))
)

# CTL and ATL in long form for one colour-encoded legend
df_lines = df.melt(id_vars=DATE, value_vars=[CTL, ATL], var_name=SERIES, value_name=LOAD)
metric_lines = (
    alt.Chart(df_lines)
    .mark_line(strokeWidth=3)
    .encode(
        x=alt.X(date_field, type="temporal", axis=None),
        y=alt.Y(LOAD, type="quantitative", title=LOAD, axis=alt.Axis(**axis_style)),
        stroke=alt.Stroke(
            SERIES,
            type="nominal",
            title="Load",
            sort=None,
            scale=alt.Scale(domain=[CTL, ATL], range=[COLOR_CTL, COLOR_ATL]),
            legend=alt.Legend(orient="right", symbolType="stroke", symbolStrokeWidth=3, symbolSize=500, **legend_style),
        ),
        strokeDash=alt.StrokeDash(
            SERIES, type="nominal", sort=None, scale=alt.Scale(domain=[CTL, ATL], range=[[1, 0], [7, 3]]), legend=None
        ),
        tooltip=[
            alt.Tooltip(date_field, type="temporal", title=DATE, format="%b %d"),
            alt.Tooltip(SERIES, type="nominal", title="Series"),
            alt.Tooltip(LOAD, type="quantitative", format=".1f"),
        ],
    )
)

top_panel = alt.layer(tsb_areas, tsb_zero, metric_lines).properties(width=640, height=270)

df_bars = df.copy()
df_bars[SERIES] = TSS
# Daily TSS as thin bars, coloured through a one-entry legend that shows a bar swatch
bar_width = 3
tss_bars = (
    alt.Chart(df_bars)
    .mark_bar(opacity=0.6, width=bar_width)
    .encode(
        x=alt.X(
            date_field,
            type="temporal",
            title=DATE,
            axis=alt.Axis(format="%b %Y", tickCount="month", labelAngle=0, **axis_style),
        ),
        y=alt.Y(TSS.translate(ESCAPE), type="quantitative", title="TSS", axis=alt.Axis(**axis_style)),
        color=alt.Color(
            SERIES,
            type="nominal",
            title="Raw input",
            scale=alt.Scale(domain=[TSS], range=[COLOR_TSS]),
            legend=alt.Legend(orient="right", symbolType="square", symbolSize=260, **legend_style),
        ),
        tooltip=[
            alt.Tooltip(date_field, type="temporal", title=DATE, format="%b %d"),
            alt.Tooltip(TSS.translate(ESCAPE), type="quantitative", title=TSS, format=".0f"),
        ],
    )
    .properties(width=640, height=125)
)

# Title sized for its length
title_str = "line-training-load-pmc · python · altair · anyplot.ai"
title_fontsize = max(round(16 * 67 / len(title_str)), 11) + 4

chart = (
    alt.vconcat(top_panel, tss_bars, spacing=8)
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.TitleParams(text=title_str, fontSize=title_fontsize, color=INK, anchor="start", offset=10),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save: a compound chart cannot fit, so scale an overshoot down and pad a shortfall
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
