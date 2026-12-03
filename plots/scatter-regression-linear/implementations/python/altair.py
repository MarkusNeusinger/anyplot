"""anyplot.ai
scatter-regression-linear: Scatter Plot with Linear Regression
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats


# Theme tokens (Imprint palette, see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the points, position 2 for the regression line and CI band
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CONFIDENCE = 0.95  # level of the confidence band around the fitted line

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (°F)"  # role: x
ENERGY = "Energy (kWh)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
np.random.seed(42)
n_obs = 100
temperature = np.random.uniform(45, 95, n_obs)
noise = np.random.normal(0, 12, n_obs)
df = pd.DataFrame({TEMPERATURE: temperature, ENERGY: 0.65 * temperature + 800 + noise})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD, Y_FIELD = TEMPERATURE.translate(ESCAPE), ENERGY.translate(ESCAPE)

# Closed-form OLS drives the confidence band and the equation / R² annotation
n = len(df)
x_mean, y_mean = df[TEMPERATURE].mean(), df[ENERGY].mean()
ss_xx = ((df[TEMPERATURE] - x_mean) ** 2).sum()
slope = ((df[TEMPERATURE] - x_mean) * (df[ENERGY] - y_mean)).sum() / ss_xx
intercept = y_mean - slope * x_mean
ss_res = ((df[ENERGY] - (slope * df[TEMPERATURE] + intercept)) ** 2).sum()
r_squared = 1 - ss_res / ((df[ENERGY] - y_mean) ** 2).sum()

x_line = np.linspace(df[TEMPERATURE].min(), df[TEMPERATURE].max(), 150)
y_line = slope * x_line + intercept
se_line = np.sqrt(ss_res / (n - 2) * (1 / n + (x_line - x_mean) ** 2 / ss_xx))
t_crit = stats.t.ppf(0.5 + CONFIDENCE / 2, n - 2)
band_label = f"{CONFIDENCE:.0%} CI"
df_band = pd.DataFrame(
    {TEMPERATURE: x_line, "lower": y_line - t_crit * se_line, "upper": y_line + t_crit * se_line, "series": band_label}
)
annotation_df = pd.DataFrame({"equation": [f"y = {slope:.2f}x + {intercept:.1f}"], "r2": [f"R² = {r_squared:.3f}"]})

# Two small legends: a pale square swatch for the band (fill channel), a stroke glyph for the line (color channel)
band_scale = alt.Scale(domain=[band_label], range=[IMPRINT_PALETTE[1]])
band_legend = alt.Legend(
    title=None, labelFontSize=10, orient="top-right", symbolType="square", symbolOpacity=0.3, symbolStrokeWidth=0
)
line_scale = alt.Scale(domain=["Regression Line"], range=[IMPRINT_PALETTE[1]])
line_legend = alt.Legend(title=None, labelFontSize=10, orient="top-right", symbolType="stroke", symbolStrokeWidth=3)

# Layers
scatter = (
    alt.Chart(df)
    .mark_point(size=100, opacity=0.65, filled=True)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", title=TEMPERATURE, scale=alt.Scale(zero=False)),
        y=alt.Y(Y_FIELD, type="quantitative", title=ENERGY, scale=alt.Scale(zero=False)),
        color=alt.value(IMPRINT_PALETTE[0]),
        tooltip=[
            alt.Tooltip(X_FIELD, type="quantitative", title=TEMPERATURE, format=".1f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title=ENERGY, format=".1f"),
        ],
    )
)

band = (
    alt.Chart(df_band)
    .mark_area(opacity=0.18, stroke=None)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", title=TEMPERATURE),
        y=alt.Y("lower:Q", title=ENERGY),
        y2="upper:Q",
        fill=alt.Fill("series:N", scale=band_scale, legend=band_legend),
    )
)

# Regression line fit natively via Altair's declarative regression transform
regression_line = (
    alt.Chart(df)
    .transform_regression(TEMPERATURE.translate(ESCAPE), ENERGY.translate(ESCAPE), method="linear")
    .transform_calculate(series="'Regression Line'")
    .mark_line(strokeWidth=3)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", title=TEMPERATURE),
        y=alt.Y(Y_FIELD, type="quantitative", title=ENERGY),
        color=alt.Color("series:N", scale=line_scale, legend=line_legend),
    )
)

annotation_eq = (
    alt.Chart(annotation_df)
    .mark_text(align="left", baseline="top", fontSize=13, fontWeight="bold", dx=12, dy=12)
    .encode(x=alt.value(0), y=alt.value(0), text="equation:N", color=alt.value(INK))
)
annotation_r2 = (
    alt.Chart(annotation_df)
    .mark_text(align="left", baseline="top", fontSize=13, fontWeight="bold", dx=12, dy=32)
    .encode(x=alt.value(0), y=alt.value(0), text="r2:N", color=alt.value(INK))
)

# Title: mandated format, length-scaled fontsize (see prompts/plot-generator.md)
title_str = "scatter-regression-linear · python · altair · anyplot.ai"
title_fontsize = round(16 * (67 / len(title_str) if len(title_str) > 67 else 1.0))

chart = (
    alt.layer(band, regression_line, scatter, annotation_eq, annotation_r2)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title(title_str, fontSize=title_fontsize, anchor="start"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridOpacity=0.12,
        gridColor=INK,
    )
    .configure_title(color=INK, fontSize=title_fontsize, anchor="start", fontWeight="normal")
    .configure_legend(labelColor=INK_SOFT)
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
