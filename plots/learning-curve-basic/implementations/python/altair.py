"""anyplot.ai
learning-curve-basic: Model Learning Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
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

# Imprint palette: all eight positions, one per curve in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRAIN_SIZE = "Training set size (samples)"  # role: train_sizes
FOLD = "Fold"  # role: fold
TRAIN_SCORE = "Training accuracy"  # role: train_scores
VALIDATION_SCORE = "Validation accuracy"  # role: validation_scores

# Data: replace this block with your own table, for example df = pd.read_csv("learning_curve.csv")
# One row per training set size and cross-validation fold.
np.random.seed(42)
train_sizes = np.linspace(100, 1000, 10).astype(int)
n_folds = 5

train_scores = np.zeros((n_folds, len(train_sizes)))
val_scores = np.zeros((n_folds, len(train_sizes)))
for i, size in enumerate(train_sizes):
    base_train = 0.98 - 0.02 * (size / 1000)
    train_scores[:, i] = np.clip(base_train + np.random.normal(0, 0.01, n_folds), 0.85, 1.0)
for i, size in enumerate(train_sizes):
    base_val = 0.70 + 0.18 * (1 - np.exp(-size / 400))
    val_scores[:, i] = np.clip(base_val + np.random.normal(0, 0.025 * np.exp(-size / 500), n_folds), 0.6, 0.95)

df = pd.DataFrame(
    {
        TRAIN_SIZE: np.repeat(train_sizes, n_folds),
        FOLD: np.tile(np.arange(1, n_folds + 1), len(train_sizes)),
        TRAIN_SCORE: train_scores.T.ravel(),
        VALIDATION_SCORE: val_scores.T.ravel(),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
CURVE = "Curve"
MEAN_SCORE = f"Accuracy (mean of {df[FOLD].nunique()} folds)"
STD_SCORE = "Std across folds"
LOWER, UPPER = "lower", "upper"

# Mean and spread across folds per size and curve
long_df = df.melt(
    id_vars=[TRAIN_SIZE, FOLD], value_vars=[TRAIN_SCORE, VALIDATION_SCORE], var_name=CURVE, value_name="score"
)
long_df[CURVE] = long_df[CURVE].map({TRAIN_SCORE: "Training", VALIDATION_SCORE: "Validation"})
grouped = long_df.groupby([CURVE, TRAIN_SIZE], sort=False)["score"]
plot_df = pd.DataFrame({MEAN_SCORE: grouped.mean(), STD_SCORE: grouped.std(ddof=0)}).reset_index()
plot_df[LOWER] = plot_df[MEAN_SCORE] - plot_df[STD_SCORE]
plot_df[UPPER] = plot_df[MEAN_SCORE] + plot_df[STD_SCORE]

x_field = TRAIN_SIZE.translate(ESCAPE)
curves = list(plot_df[CURVE].unique())
color_scale = alt.Scale(domain=curves, range=IMPRINT_PALETTE)
y_scale = alt.Scale(
    domain=[float(np.floor(plot_df[LOWER].min() * 20) / 20), float(np.ceil(plot_df[UPPER].max() * 20) / 20)]
)
x_enc = alt.X(
    x_field, type="quantitative", title=TRAIN_SIZE, axis=alt.Axis(values=sorted(plot_df[TRAIN_SIZE].unique().tolist()))
)

band = (
    alt.Chart(plot_df)
    .mark_area(opacity=0.2)
    .encode(
        x=x_enc,
        y=alt.Y(LOWER, type="quantitative", scale=y_scale, title=MEAN_SCORE),
        y2=UPPER,
        color=alt.Color(CURVE, type="nominal", scale=color_scale, title=CURVE, sort=None),
    )
)

line = (
    alt.Chart(plot_df)
    .mark_line(strokeWidth=2.5, point=alt.OverlayMarkDef(size=60, filled=True))
    .encode(
        x=x_enc,
        y=alt.Y(MEAN_SCORE.translate(ESCAPE), type="quantitative", scale=y_scale, title=MEAN_SCORE),
        color=alt.Color(CURVE, type="nominal", scale=color_scale, title=CURVE, sort=None),
        tooltip=[
            alt.Tooltip(x_field, type="quantitative", title=TRAIN_SIZE),
            alt.Tooltip(CURVE, type="nominal", title=CURVE),
            alt.Tooltip(MEAN_SCORE.translate(ESCAPE), type="quantitative", format=".3f", title=MEAN_SCORE),
            alt.Tooltip(STD_SCORE, type="quantitative", format=".3f", title=STD_SCORE),
        ],
    )
)

chart = (
    alt.layer(band, line)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("learning-curve-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.1,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=10,
        symbolOpacity=1,
        symbolType="stroke",
        padding=6,
        cornerRadius=4,
    )
    .interactive()
)

# Save: pad only if the size is off, never crop
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
