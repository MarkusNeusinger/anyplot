""" anyplot.ai
calibration-curve: Calibration Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.calibration import calibration_curve


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BINS = 10  # the spec's default: equal-width bins of 0.1

# Columns: set these to your table's column names
Y_TRUE = "Loan defaulted (1 = yes)"  # role: y_true
Y_PROB = ["Gradient boosting classifier"]  # role: y_prob

# Data: replace this block with your own table, for example df = pd.read_csv("predictions.csv")
np.random.seed(42)
n_samples = 2000
labels = np.random.binomial(1, 0.4, n_samples)
base_prob = labels * 0.6 + (1 - labels) * 0.3
scores = np.clip(base_prob + np.random.normal(0, 0.15, n_samples), 0.01, 0.99)
df = pd.DataFrame({Y_TRUE: labels, Y_PROB[0]: scores})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
MEAN_PRED = "Mean predicted probability"
FRAC_POS = "Fraction of positives (observed default rate)"
SERIES = "Series"
PERFECT = "Perfect calibration"

MODEL = Y_PROB[0]
valid = df.dropna(subset=[Y_TRUE, MODEL])
outcome = (valid[Y_TRUE] > valid[Y_TRUE].min()).astype(int)  # 1 for the positive class, whatever its coding
prob = valid[MODEL] / max(1.0, valid[MODEL].max())  # percent or other scales fold back into 0..1
frac_pos, mean_pred = calibration_curve(outcome, prob, n_bins=N_BINS)
brier = np.mean((prob - outcome) ** 2)

curve_df = pd.DataFrame({MEAN_PRED: mean_pred, FRAC_POS: frac_pos, SERIES: MODEL})
diagonal_df = pd.DataFrame({MEAN_PRED: [0, 1], FRAC_POS: [0, 1], SERIES: PERFECT})

prob_x = alt.X(
    MEAN_PRED.translate(ESCAPE),
    type="quantitative",
    title=MEAN_PRED,
    scale=alt.Scale(domain=[0, 1]),
    axis=alt.Axis(tickCount=10),
)
prob_y = alt.Y(FRAC_POS.translate(ESCAPE), type="quantitative", title=FRAC_POS, scale=alt.Scale(domain=[0, 1]))
series_scale = alt.Scale(domain=[MODEL, PERFECT], range=IMPRINT_PALETTE[:2])
series_color = alt.Color(
    SERIES,
    type="nominal",
    title=None,
    sort=None,
    scale=series_scale,
    legend=alt.Legend(orient="none", legendX=470, legendY=120, labelFontSize=11, symbolStrokeWidth=3, padding=6),
)
series_dash = alt.StrokeDash(
    SERIES, type="nominal", title=None, sort=None, scale=alt.Scale(domain=[MODEL, PERFECT], range=[[1, 0], [6, 4]])
)

diagonal = (
    alt.Chart(diagonal_df)
    .mark_line(strokeWidth=2)
    .encode(x=prob_x, y=prob_y, color=series_color, strokeDash=series_dash)
)
curve = (
    alt.Chart(curve_df)
    .mark_line(strokeWidth=2.5)
    .encode(x=prob_x, y=prob_y, color=series_color, strokeDash=series_dash)
)
points = (
    alt.Chart(curve_df)
    .mark_point(filled=True, size=70, opacity=1)
    .encode(
        x=prob_x,
        y=prob_y,
        color=alt.Color(SERIES, type="nominal", legend=None, scale=series_scale),
        tooltip=[
            alt.Tooltip(MEAN_PRED.translate(ESCAPE), format=".3f"),
            alt.Tooltip(FRAC_POS.translate(ESCAPE), format=".3f"),
        ],
    )
)
calibration_panel = alt.layer(diagonal, curve, points).properties(
    width=700,
    height=185,
    title=alt.Title(
        "calibration-curve · python · altair · anyplot.ai",
        subtitle=f"{MODEL} on loan default screening · Brier score {brier:.4f}",
        fontSize=16,
        subtitleFontSize=11,
        subtitleColor=INK_SOFT,
        anchor="start",
    ),
)

histogram_panel = (
    alt.Chart(df)
    .mark_bar(color=IMPRINT_PALETTE[0], opacity=0.85, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(
            MODEL.translate(ESCAPE),
            type="quantitative",
            bin=alt.Bin(maxbins=20, extent=[0, 1]),
            title="Predicted probability",
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(tickCount=10),
        ),
        y=alt.Y("count()", title="Samples per bin"),
    )
    .properties(
        width=700,
        height=70,
        title=alt.Title("Distribution of predicted probabilities", fontSize=12, anchor="start", color=INK),
    )
)

chart = (
    alt.vconcat(calibration_panel, histogram_panel, spacing=14)
    .properties(background=PAGE_BG, padding=10)
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=PAGE_BG, strokeColor=INK_SOFT, labelColor=INK, titleColor=INK)
)

# Save: the compound chart ignores autosize fit, so scale an overshoot and pad a shortfall to the canvas
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
