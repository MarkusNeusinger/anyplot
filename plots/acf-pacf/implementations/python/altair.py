""" anyplot.ai
acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from statsmodels.tsa.stattools import acf, pacf


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (all eight positions) plus semantic anchors for this chart
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SIGNIFICANT_COLOR = IMPRINT_PALETTE[0]  # brand green → notable statistical finding
SEASONAL_COLOR = "#DDCC77"  # amber anchor → special periodic pattern
NONSIG_COLOR = INK_MUTED  # theme-adaptive muted → neutral/secondary lags
CI_COLOR = IMPRINT_PALETTE[4]  # matte red → confidence boundary

# Constants
N_LAGS = 35  # 30-40 lags by default
SEASON = 12  # seasonal period in observations
CI_Z = 1.96  # 95% confidence bound = CI_Z / sqrt(N)

# Columns: set these to your table's column names
VALUE = "Passengers (thousands)"  # role: value
LAG = "Lag (months)"  # role: extra
CORRELATION = "Correlation"  # role: extra
STATUS = "Lag type"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
np.random.seed(42)
n_obs = 200
t = np.arange(n_obs)
df = pd.DataFrame({VALUE: 100 + 0.05 * t + 10 * np.sin(2 * np.pi * t / SEASON) + np.random.normal(0, 2, n_obs)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
series = df[VALUE].dropna().to_numpy()
ci_bound = CI_Z / np.sqrt(len(series))
n_lags = min(N_LAGS, len(series) // 2 - 1)
acf_values = acf(series, nlags=n_lags, fft=True)
pacf_values = pacf(series, nlags=n_lags, method="ywm")

SIG, SEAS, NONSIG = "Significant", f"Seasonal ({SEASON}-month)", "Non-significant"


def lag_table(values, first_lag):
    """One row per lag with its significance class (seasonal lags are the multiples of SEASON)."""
    lags = np.arange(first_lag, len(values))
    kind = np.where(np.abs(values[first_lag:]) > ci_bound, SIG, NONSIG)
    kind = np.where((lags % SEASON == 0) & (lags > 0), SEAS, kind)
    return pd.DataFrame({LAG: lags, CORRELATION: values[first_lag:], STATUS: kind})


acf_df = lag_table(acf_values, 0)  # lag 0 is always 1.0
pacf_df = lag_table(pacf_values, 1)  # PACF starts at lag 1

LAG_F, CORR_F, STATUS_F = (c.translate(ESCAPE) for c in (LAG, CORRELATION, STATUS))
cat_color = alt.Color(
    STATUS_F,
    type="nominal",
    title=STATUS,
    scale=alt.Scale(domain=[SIG, SEAS, NONSIG], range=[SIGNIFICANT_COLOR, SEASONAL_COLOR, NONSIG_COLOR]),
)
x_lag = alt.X(LAG_F, type="quantitative", title=LAG, axis=alt.Axis(labelFontSize=10, titleFontSize=12))
tooltip = [
    alt.Tooltip(LAG_F, type="quantitative", title="Lag"),
    alt.Tooltip(CORR_F, type="quantitative", title=CORRELATION, format=".3f"),
    alt.Tooltip(STATUS_F, type="nominal", title=STATUS),
]

# Background layers — CI band, CI lines, zero baseline
ci_lines = (
    alt.Chart(pd.DataFrame({"y": [ci_bound, -ci_bound]}))
    .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, opacity=0.7)
    .encode(y="y:Q", color=alt.value(CI_COLOR))
)
zero_line = (
    alt.Chart(pd.DataFrame({"y": [0]}))
    .mark_rule(strokeWidth=1, opacity=0.25)
    .encode(y="y:Q", color=alt.value(INK_SOFT))
)


panels = []
for name, table in (("ACF", acf_df), ("PACF", pacf_df)):
    # Hover fades the other lags in the interactive HTML (all opaque in the static PNG)
    # Pad the domain so the outermost dots are not cut by the panel edge
    y_scale = alt.Scale(
        domain=[min(table[CORRELATION].min(), -ci_bound) - 0.07, max(table[CORRELATION].max(), ci_bound) + 0.07],
        nice=False,
    )
    sel = alt.selection_point(name=f"sel_{name}", fields=[LAG], on="pointerover", empty=True)
    fade = alt.condition(sel, alt.value(1.0), alt.value(0.3))
    band = (
        alt.Chart(pd.DataFrame({"x0": [table[LAG].min()], "x1": [table[LAG].max()], "u": [ci_bound], "l": [-ci_bound]}))
        .mark_rect(opacity=0.08)
        .encode(x="x0:Q", x2="x1:Q", y="u:Q", y2="l:Q", color=alt.value(CI_COLOR))
    )
    stems = (
        alt.Chart(table)
        .mark_rule(strokeWidth=3)
        .encode(
            x=x_lag,
            y=alt.Y(
                CORR_F,
                type="quantitative",
                title=name,
                scale=y_scale,
                axis=alt.Axis(labelFontSize=10, titleFontSize=12),
            ),
            y2=alt.Y2(datum=0),
            color=cat_color,
            opacity=fade,
            tooltip=tooltip,
        )
    )
    dots = (
        alt.Chart(table)
        .mark_circle(size=80, strokeWidth=1.5)
        .encode(
            x=x_lag,
            y=alt.Y(CORR_F, type="quantitative", scale=y_scale),
            color=cat_color,
            # Pale amber dots get an ink outline so they keep contrast on the light page
            stroke=alt.condition(f"datum['{STATUS}'] === '{SEAS}'", alt.value(INK_SOFT), alt.value(None)),
            opacity=fade,
            tooltip=tooltip,
        )
        .add_params(sel)
    )
    panels.append((band + ci_lines + zero_line + stems + dots).properties(width=580, height=150))

chart = (
    alt.vconcat(*panels, spacing=16)  # 16 px: the layout the hover layer used to add to the chart height
    .properties(
        background=PAGE_BG,
        title=alt.Title(
            text="acf-pacf · python · altair · anyplot.ai",
            subtitle=(
                f"Seasonal period ≈ {SEASON} months · Amber stems mark seasonal lags · "
                f"Dashed red lines: 95 % confidence bounds (±{CI_Z}/√N = ±{ci_bound:.2f})"
            ),
            fontSize=16,
            subtitleFontSize=10,
            color=INK,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_axisY(grid=True, gridOpacity=0.12, gridDash=[4, 4], gridColor=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=8,
    )
)

# Save PNG and HTML, then pad PNG to exact 3200×1800 target
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
