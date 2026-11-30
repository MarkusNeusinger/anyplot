"""anyplot.ai
calibration-beer-lambert: Beer-Lambert Calibration Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 (brand green) for the standards, position 4 (ochre) for the unknown sample
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]
UNKNOWN_COLOR = IMPRINT_PALETTE[3]

# Constants
UNKNOWN_ABSORBANCE = 0.38  # measured absorbance of the sample whose concentration is read off the curve
CONFIDENCE = 0.95  # coverage of the prediction interval

# Column names
CONCENTRATION = "Concentration (mg/L)"  # role: concentration
ABSORBANCE = "Absorbance"  # role: absorbance

# Data: replace this block with your own table, for example df = pd.read_csv("standards.csv")
# UV-Vis spectrophotometry calibration standards, blank included
np.random.seed(42)
concentrations = np.array([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0])
epsilon_l = 0.045  # molar absorptivity times path length, A = epsilon * l * c
measured_absorbance = epsilon_l * concentrations + np.random.normal(0, 0.008, len(concentrations))
measured_absorbance[0] = max(measured_absorbance[0], 0.002)
df = pd.DataFrame({CONCENTRATION: concentrations, ABSORBANCE: measured_absorbance})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
CONC_FIELD = CONCENTRATION.translate(ESCAPE)
ABS_FIELD = ABSORBANCE.translate(ESCAPE)

# Ordinary least squares fit, R² and prediction interval
x = df[CONCENTRATION].to_numpy(dtype=float)
y = df[ABSORBANCE].to_numpy(dtype=float)
n = len(x)
x_mean = x.mean()
ss_xx = np.sum((x - x_mean) ** 2)
slope = np.sum((x - x_mean) * (y - y.mean())) / ss_xx
intercept = y.mean() - slope * x_mean
ss_res = np.sum((y - (slope * x + intercept)) ** 2)
r_squared = 1 - ss_res / np.sum((y - y.mean()) ** 2)

x_max = x.max() * 1.07
x_min = -x.max() * 0.025
x_fit = np.linspace(0, x_max, 200)
y_fit = slope * x_fit + intercept
se_pred = np.sqrt(ss_res / (n - 2) * (1 + 1 / n + (x_fit - x_mean) ** 2 / ss_xx))
t_val = stats.t.ppf(0.5 + CONFIDENCE / 2, n - 2)
fit_df = pd.DataFrame(
    {CONCENTRATION: x_fit, ABSORBANCE: y_fit, "Upper": y_fit + t_val * se_pred, "Lower": y_fit - t_val * se_pred}
)

y_top = max(fit_df["Upper"].max(), y.max(), UNKNOWN_ABSORBANCE) * 1.04
y_min = -y_top * 0.025

# Unknown sample read from the curve
unknown_conc = (UNKNOWN_ABSORBANCE - intercept) / slope
unknown_df = pd.DataFrame({CONCENTRATION: [unknown_conc], ABSORBANCE: [UNKNOWN_ABSORBANCE]})
hline_df = pd.DataFrame({CONCENTRATION: [x_min, unknown_conc], ABSORBANCE: [UNKNOWN_ABSORBANCE] * 2})
vline_df = pd.DataFrame({CONCENTRATION: [unknown_conc] * 2, ABSORBANCE: [y_min, UNKNOWN_ABSORBANCE]})

# Shared scales, limits derived from the data
x_scale = alt.Scale(domain=[x_min, x_max], nice=False)
y_scale = alt.Scale(domain=[y_min, y_top], nice=False)
x_enc = alt.X(CONC_FIELD, type="quantitative", scale=x_scale, title=CONCENTRATION)
y_enc = alt.Y(ABS_FIELD, type="quantitative", scale=y_scale, title=ABSORBANCE)

# Prediction interval band, drawn first so it sits behind everything
band = (
    alt.Chart(fit_df)
    .mark_area(opacity=0.15, color=BRAND)
    .encode(x=x_enc, y=alt.Y("Lower", type="quantitative", scale=y_scale, title=ABSORBANCE), y2="Upper")
)

# Regression line through the standards
reg_line = (
    alt.Chart(df)
    .mark_line(color=BRAND, strokeWidth=2.5)
    .transform_regression(CONC_FIELD, ABS_FIELD)
    .encode(x=x_enc, y=y_enc)
)

# Calibration standards with hover highlighting
highlight = alt.selection_point(on="pointerover", nearest=True, empty=False)
points = (
    alt.Chart(df)
    .mark_point(filled=True, color=BRAND, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=y_enc,
        size=alt.condition(highlight, alt.value(280), alt.value(200)),
        tooltip=[
            alt.Tooltip(CONC_FIELD, type="quantitative", title=CONCENTRATION, format=".1f"),
            alt.Tooltip(ABS_FIELD, type="quantitative", title=ABSORBANCE, format=".4f"),
        ],
    )
    .add_params(highlight)
)

# Dashed projection lines from the unknown sample to both axes
dash = {"color": UNKNOWN_COLOR, "strokeWidth": 1.8, "strokeDash": [8, 6]}
h_line = alt.Chart(hline_df).mark_line(**dash).encode(x=x_enc, y=y_enc)
v_line = alt.Chart(vline_df).mark_line(**dash).encode(x=x_enc, y=y_enc)

# Unknown sample marker and label
unknown_pt = (
    alt.Chart(unknown_df)
    .mark_point(size=260, filled=True, color=UNKNOWN_COLOR, stroke=PAGE_BG, strokeWidth=1.5, shape="diamond")
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(CONC_FIELD, type="quantitative", title="Predicted concentration", format=".2f"),
            alt.Tooltip(ABS_FIELD, type="quantitative", title="Measured absorbance", format=".4f"),
        ],
    )
)
unknown_label = (
    alt.Chart(unknown_df.assign(text=f"Unknown ({unknown_conc:.1f} mg/L)"))
    .mark_text(fontSize=12, align="right", dx=-16, dy=-14, fontWeight="bold", color=UNKNOWN_COLOR)
    .encode(x=x_enc, y=y_enc, text="text:N")
)

# Regression equation and R², lower right where the band leaves room
sign = "+" if intercept >= 0 else "−"
eq_text = f"y = {slope:.4f}x {sign} {abs(intercept):.4f}    R² = {r_squared:.4f}"
eq_df = pd.DataFrame({CONCENTRATION: [x_max * 0.98], ABSORBANCE: [y_fit.max() * 0.06], "text": [eq_text]})
eq_label = (
    alt.Chart(eq_df).mark_text(fontSize=12, align="right", color=INK_SOFT).encode(x=x_enc, y=y_enc, text="text:N")
)

# Direct label for the prediction band, above its upper edge at the right end
band_df = pd.DataFrame(
    {
        CONCENTRATION: [x_max * 0.98],
        ABSORBANCE: [fit_df["Upper"].iloc[-1]],
        "text": [f"{CONFIDENCE:.0%} prediction interval"],
    }
)
band_label = (
    alt.Chart(band_df)
    .mark_text(fontSize=12, align="right", dy=-10, color=BRAND, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="text:N")
)

# Title, font size scaled for its length
title_str = "calibration-beer-lambert · python · altair · anyplot.ai"
title_fs = round(16 * min(1.0, 67 / len(title_str)))

chart = (
    alt.layer(band, reg_line, points, h_line, v_line, unknown_pt, unknown_label, eq_label, band_label)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=title_fs, fontWeight="bold"),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        grid=False,
        domainColor=INK_SOFT,
        domainWidth=0.6,
        tickColor=INK_SOFT,
        tickSize=5,
        tickWidth=0.6,
    )
    .configure_title(color=INK)
    .interactive()
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Centre on the exact target canvas if the render is off size (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
