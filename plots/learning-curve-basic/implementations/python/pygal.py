""" anyplot.ai
learning-curve-basic: Model Learning Curve
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TRAIN_SIZE = "Training set size (samples)"  # role: train_sizes
FOLD = "Fold"  # role: extra
TRAIN_SCORE = "Training score"  # role: train_scores
VALIDATION_SCORE = "Validation score"  # role: validation_scores

# Data: replace this block with your own table, for example df = pd.read_csv("learning_curve.csv")
rng = np.random.default_rng(42)
sizes = np.arange(100, 1001, 100)
n_folds = 5
decay = (np.exp(-(sizes - sizes.min()) / 250) - np.exp(-3.6)) / (1 - np.exp(-3.6))
df = pd.DataFrame(
    {
        TRAIN_SIZE: np.repeat(sizes, n_folds),
        FOLD: np.tile(np.arange(1, n_folds + 1), len(sizes)),
        TRAIN_SCORE: np.repeat(0.90 + 0.05 * decay, n_folds)
        + rng.standard_normal(len(sizes) * n_folds) * np.repeat(0.006 + 0.010 * decay, n_folds),
        VALIDATION_SCORE: np.repeat(0.87 - 0.17 * decay, n_folds)
        + rng.standard_normal(len(sizes) * n_folds) * np.repeat(0.012 + 0.025 * decay, n_folds),
    }
)
df[[TRAIN_SCORE, VALIDATION_SCORE]] = df[[TRAIN_SCORE, VALIDATION_SCORE]].clip(upper=0.995)

# Plot: mean and ±1 std across folds at every training size
stats = df.groupby(TRAIN_SIZE, sort=True)[[TRAIN_SCORE, VALIDATION_SCORE]].agg(["mean", "std"])
x_values = stats.index.tolist()
means = {col: stats[(col, "mean")] for col in (TRAIN_SCORE, VALIDATION_SCORE)}
spreads = {col: stats[(col, "std")] for col in (TRAIN_SCORE, VALIDATION_SCORE)}

low = min(df[TRAIN_SCORE].min(), df[VALIDATION_SCORE].min())
high = max(df[TRAIN_SCORE].max(), df[VALIDATION_SCORE].max())
pad = (high - low) * 0.08
x_pad = (max(x_values) - min(x_values)) * 0.06

# Series order: two ±1 std bands (translucent fill), then the two mean curves on top
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]),
    opacity=0.28,
    opacity_hover=0.4,
    title_font_size=60,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="learning-curve-basic · python · pygal · anyplot.ai",
    x_title=TRAIN_SIZE,
    y_title="Accuracy score (mean ± 1 SD)",
    show_dots=True,
    dots_size=9,
    show_x_guides=False,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_box_size=36,
    truncate_legend=-1,
    legend_at_bottom_columns=2,
    range=(low - pad, high + pad),
    xrange=(min(x_values) - x_pad, max(x_values) + x_pad),
    x_labels=x_values,
    margin=50,
    margin_bottom=30,
    value_formatter=lambda v: f"{v:.2f}",
)

# Variability across folds: each band is one closed polygon (upper edge, then lower edge reversed), no legend entry
for column in (TRAIN_SCORE, VALIDATION_SCORE):
    known = spreads[column].notna()  # a size with a single row has no spread, so no band there
    if known.sum() < 2:
        continue
    xs = np.asarray(x_values)[known.to_numpy()].tolist()
    upper = (means[column] + spreads[column])[known].round(4).tolist()
    lower = (means[column] - spreads[column])[known].round(4).tolist()
    polygon = list(zip(xs, upper, strict=True)) + list(zip(xs[::-1], lower[::-1], strict=True))
    chart.add(
        None,
        polygon,
        fill=True,
        show_dots=False,
        stroke_style={"width": 1, "dasharray": "0, 100000", "linecap": "butt"},
    )

for column in (TRAIN_SCORE, VALIDATION_SCORE):
    chart.add(column, list(zip(x_values, means[column].round(4).tolist(), strict=True)), stroke_style={"width": 7})

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
