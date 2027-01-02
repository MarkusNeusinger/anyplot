""" anyplot.ai
scatter-regression-polynomial: Scatter Plot with Polynomial Regression
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: scatter points take position 1, the fitted curve and band position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DEGREE = 2  # quadratic fit, the spec's default
BAND_Z = 1.96  # ~95 % empirical band around the fit

# Columns: set these to your table's column names
FERTILIZER = "Fertilizer (kg/ha)"  # role: x
CROP_YIELD = "Crop Yield (tons/ha)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
rng = np.random.default_rng(42)
n_points = 80
fertilizer = np.sort(rng.uniform(0, 250, n_points))
# Diminishing returns: wheat yield rises to a top near 180 kg/ha and declines at higher doses
expected = 10.4 - 7.4 * ((fertilizer - 180) / 180) ** 2
crop_yield = expected + rng.normal(0, 0.6, n_points)
df = pd.DataFrame({FERTILIZER: fertilizer, CROP_YIELD: crop_yield})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD = FERTILIZER.translate(ESCAPE)
Y_FIELD = CROP_YIELD.translate(ESCAPE)

valid = df.dropna(subset=[FERTILIZER, CROP_YIELD])  # a missing value skips its row in the fit
x = valid[FERTILIZER].to_numpy()
y = valid[CROP_YIELD].to_numpy()
coeffs = np.polyfit(x, y, DEGREE)
ss_res = np.sum((y - np.polyval(coeffs, x)) ** 2)
r_squared = 1 - ss_res / np.sum((y - y.mean()) ** 2)
band_halfwidth = BAND_Z * np.sqrt(ss_res / (len(valid) - DEGREE - 1))
a, b, c = coeffs
equation = f"y = {a:.3g}x² {'−' if b < 0 else '+'} {abs(b):.3g}x {'−' if c < 0 else '+'} {abs(c):.3g}"

# Vertex of the fitted parabola: the focal point (only meaningful when the fit opens downward)
x_peak = -b / (2 * a)
peak_in_range = a < 0 and x.min() <= x_peak <= x.max()

x_span, y_span = x.max() - x.min(), y.max() - y.min()
X_SCALE = alt.Scale(zero=False, domain=[x.min() - 0.03 * x_span, x.max() + 0.03 * x_span], nice=False)
Y_SCALE = alt.Scale(zero=False, domain=[y.min() - 0.22 * y_span, y.max() + 0.3 * y_span], nice=False)
x_smooth = np.linspace(x.min(), x.max(), 200)
y_smooth = np.polyval(coeffs, x_smooth)
df_curve = pd.DataFrame(
    {FERTILIZER: x_smooth, CROP_YIELD: y_smooth, "Lower": y_smooth - band_halfwidth, "Upper": y_smooth + band_halfwidth}
)

# Hover selection highlights the nearest point and drives its tooltip
hover = alt.selection_point(on="pointerover", nearest=True, fields=[FERTILIZER], empty=False)

band = (
    alt.Chart(df_curve)
    .mark_area(color=IMPRINT_PALETTE[1], opacity=0.15)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE, title=FERTILIZER),
        y=alt.Y("Lower:Q", title=CROP_YIELD, scale=Y_SCALE),
        y2="Upper:Q",
    )
)

scatter = (
    alt.Chart(df)
    .mark_circle(color=IMPRINT_PALETTE[0], stroke=PAGE_BG, strokeWidth=0.75)
    .encode(
        x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE, title=FERTILIZER),
        y=alt.Y(Y_FIELD, type="quantitative", scale=Y_SCALE, title=CROP_YIELD),
        size=alt.condition(hover, alt.value(260), alt.value(110)),
        opacity=alt.condition(hover, alt.value(0.95), alt.value(0.65)),
        tooltip=[
            alt.Tooltip(X_FIELD, type="quantitative", title=FERTILIZER, format=".1f"),
            alt.Tooltip(Y_FIELD, type="quantitative", title=CROP_YIELD, format=".2f"),
        ],
    )
    .add_params(hover)
)

curve = (
    alt.Chart(df_curve)
    .mark_line(size=3, color=IMPRINT_PALETTE[1])
    .encode(x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE), y=alt.Y(Y_FIELD, type="quantitative", scale=Y_SCALE))
)

band_label_df = df_curve.iloc[[150]].assign(label="95 % prediction band (±1.96 σ)")
band_label = (
    alt.Chart(band_label_df)
    .mark_text(align="center", baseline="top", dy=10, fontSize=15, color=INK_SOFT)
    .encode(x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE), y=alt.Y("Lower:Q", scale=Y_SCALE), text="label:N")
)

layers = [band, scatter, curve, band_label]

if peak_in_range:
    y_peak = np.polyval(coeffs, x_peak)
    peak_df = pd.DataFrame(
        {FERTILIZER: [x_peak], CROP_YIELD: [y_peak], "label": [f"Peak: {y_peak:.1f} t/ha @ {x_peak:.0f} kg/ha"]}
    )
    peak_marker = (
        alt.Chart(peak_df)
        .mark_point(shape="diamond", size=300, filled=True, color=INK, stroke=PAGE_BG, strokeWidth=1.5)
        .encode(
            x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE), y=alt.Y(Y_FIELD, type="quantitative", scale=Y_SCALE)
        )
    )
    peak_label = (
        alt.Chart(peak_df)
        .mark_text(align="right", baseline="bottom", dx=-12, dy=-34, fontSize=15, fontWeight="bold", color=INK)
        .encode(
            x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE),
            y=alt.Y(Y_FIELD, type="quantitative", scale=Y_SCALE),
            text="label:N",
        )
    )
    layers += [peak_marker, peak_label]

# R² and equation sit in the upper-left corner, anchored at the left edge of the data and the top of the points
stats_df = pd.DataFrame(
    {FERTILIZER: [x.min()], CROP_YIELD: [y.max()], "r2": [f"R² = {r_squared:.3f}"], "eq": [equation]}
)
stats_base = alt.Chart(stats_df).encode(
    x=alt.X(X_FIELD, type="quantitative", scale=X_SCALE), y=alt.Y(Y_FIELD, type="quantitative", scale=Y_SCALE)
)
r2_annotation = stats_base.mark_text(
    align="left", baseline="top", dx=6, fontSize=20, fontWeight="bold", color=INK
).encode(text="r2:N")
eq_annotation = stats_base.mark_text(align="left", baseline="top", dx=6, dy=30, fontSize=16, color=INK_SOFT).encode(
    text="eq:N"
)
layers += [r2_annotation, eq_annotation]

chart = (
    alt.layer(*layers)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("scatter-regression-polynomial · python · altair · anyplot.ai", fontSize=18, anchor="middle"),
    )
    .configure_axis(
        labelFontSize=13,
        titleFontSize=15,
        tickSize=6,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
    .interactive()
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# A fitted single/layered chart lands on the canvas; pad a shortfall, never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
