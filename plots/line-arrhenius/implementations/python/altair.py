"""anyplot.ai
line-arrhenius: Arrhenius Plot for Reaction Kinetics
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome (Imprint palette)
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
BRAND = "#009E73"

# Constants
R = 8.314  # gas constant, J/(mol·K)

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature_K
RATE_CONSTANT = "Rate constant k (s⁻¹)"  # role: rate_constant_k

# Data: replace this block with your own table, for example df = pd.read_csv("rates.csv")
# First-order decomposition reaction measured at 12 temperatures (Ea = 75 kJ/mol, A = 1.5e12 s⁻¹)
np.random.seed(42)
temperature_K = np.array([300, 325, 350, 375, 400, 425, 450, 475, 500, 525, 550, 600])
ln_k_true = np.log(1.5e12) - 75000 / (R * temperature_K)
ln_k_measured = ln_k_true + np.random.normal(0, 0.15, len(temperature_K))
df = pd.DataFrame({TEMPERATURE: temperature_K, RATE_CONSTANT: np.exp(ln_k_measured)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
INV_T = "1/T (K⁻¹)"
LN_K = "ln(k)"
LABEL = "label"

plot_df = pd.DataFrame({INV_T: 1.0 / df[TEMPERATURE], LN_K: np.log(df[RATE_CONSTANT]), TEMPERATURE: df[TEMPERATURE]})
inv_t = plot_df[INV_T].to_numpy()
ln_k = plot_df[LN_K].to_numpy()
x_span = inv_t.max() - inv_t.min()
y_span = ln_k.max() - ln_k.min()

# Linear fit: slope = -Ea/R
slope_fit, intercept_fit = np.polyfit(inv_t, ln_k, 1)
residuals = ln_k - (slope_fit * inv_t + intercept_fit)
r_squared = 1 - np.sum(residuals**2) / np.sum((ln_k - ln_k.mean()) ** 2)
ea_kj = -slope_fit * R / 1000

# Shared scales
x_pad = 0.06 * x_span
x_scale = alt.Scale(domain=[inv_t.min() - x_pad, inv_t.max() + x_pad], nice=False)
y_scale = alt.Scale(domain=[ln_k.min() - 0.2 * y_span, ln_k.max() + 0.08 * y_span])
x_enc = alt.X(
    INV_T.translate(ESCAPE), type="quantitative", scale=x_scale, title=INV_T, axis=alt.Axis(tickCount=8, format=".4f")
)
y_enc = alt.Y(LN_K.translate(ESCAPE), type="quantitative", scale=y_scale, title=LN_K)

# Regression line via native transform_regression
reg_line = (
    alt.Chart(plot_df)
    .mark_line(strokeWidth=3, color=BRAND)
    .transform_regression(
        INV_T.translate(ESCAPE), LN_K.translate(ESCAPE), extent=[inv_t.min() - x_pad / 2, inv_t.max() + x_pad / 2]
    )
    .encode(x=x_enc, y=y_enc)
)

# Data points with interactive hover highlight
highlight = alt.selection_point(on="pointerover", nearest=True, empty=False)

points = (
    alt.Chart(plot_df)
    .mark_point(filled=True, color=BRAND, stroke="white", strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=y_enc,
        size=alt.condition(highlight, alt.value(450), alt.value(260)),
        tooltip=[
            alt.Tooltip(TEMPERATURE.translate(ESCAPE), type="quantitative", title=TEMPERATURE, format=".0f"),
            alt.Tooltip(INV_T.translate(ESCAPE), type="quantitative", title=INV_T, format=".5f"),
            alt.Tooltip(LN_K.translate(ESCAPE), type="quantitative", title=LN_K, format=".2f"),
        ],
    )
    .add_params(highlight)
)


# Text layers share one encoding: a position in data units and a label
text_enc = {"x": x_enc, "y": y_enc, "text": alt.Text(LABEL, type="nominal")}
x_left = inv_t.min() + 0.1 * x_span

# Annotations: Ea and R² at the upper left, above the data cloud
ea_label = (
    alt.Chart(
        pd.DataFrame(
            {
                INV_T: [x_left],
                LN_K: [ln_k.max() + 0.05 * y_span],
                LABEL: [f"Eₐ = {ea_kj:.1f} kJ/mol  ·  R² = {r_squared:.4f}"],
            }
        )
    )
    .mark_text(fontSize=15, align="left", fontWeight="bold", color=BRAND)
    .encode(**text_enc)
)
slope_label = (
    alt.Chart(
        pd.DataFrame(
            {INV_T: [x_left], LN_K: [ln_k.max() - 0.01 * y_span], LABEL: [f"slope = −Eₐ/R = {slope_fit:.0f} K"]}
        )
    )
    .mark_text(fontSize=14, align="left", fontStyle="italic", color=INK_SOFT)
    .encode(**text_enc)
)

# Secondary x-axis: original temperatures at their 1/T positions
temp_labels = pd.DataFrame(
    {INV_T: inv_t[::2], LN_K: ln_k.min() - 0.06 * y_span, LABEL: [f"{int(t)} K" for t in plot_df[TEMPERATURE][::2]]}
)
temp_tick_labels = alt.Chart(temp_labels).mark_text(fontSize=13, color=INK_MUTED).encode(**text_enc)
temp_axis_label = (
    alt.Chart(pd.DataFrame({INV_T: [inv_t.mean()], LN_K: [ln_k.min() - 0.13 * y_span], LABEL: [TEMPERATURE]}))
    .mark_text(fontSize=13, color=INK_MUTED, fontStyle="italic")
    .encode(**text_enc)
)

# Reference rule at ln(k) = 0 (rate constant = 1 s⁻¹ boundary)
zero_rule = (
    alt.Chart(pd.DataFrame({LN_K: [0]}))
    .mark_rule(strokeDash=[4, 4], color=INK_MUTED, opacity=0.35, strokeWidth=1)
    .encode(y=y_enc)
)

# Combine all layers
chart = (
    alt.layer(zero_rule, reg_line, points, ea_label, slope_label, temp_tick_labels, temp_axis_label)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "line-arrhenius · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="First-Order Decomposition · Rate Constants vs Inverse Temperature",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        titleFont="Helvetica Neue, Arial, sans-serif",
        labelFont="Helvetica Neue, Arial, sans-serif",
        titleColor=INK,
        labelColor=INK_SOFT,
        grid=False,
        domain=False,
        tickColor=INK_MUTED,
        tickSize=5,
        tickWidth=0.6,
    )
    .configure_axisY(grid=True, gridColor=INK_MUTED, gridOpacity=0.15, gridWidth=0.5)
    .configure_title(font="Helvetica Neue, Arial, sans-serif", color=INK)
    .interactive()
)

# Save PNG at 4x, then centre on the exact 3200×1800 canvas if it lands off target (never crop)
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
