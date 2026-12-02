""" anyplot.ai
histogram-kde: Histogram with KDE Overlay
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import gaussian_kde


# Theme-adaptive tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"  # Position 1 - first series
ACCENT = "#C475FD"  # Position 2 - for KDE line

# Column constants
SCORE = "Test score"  # role: values
DENSITY = "Density"  # role: extra

# Data: replace this block with your own table, for example df = pd.DataFrame({SCORE: pd.read_csv("scores.csv")["score"]})
# Bimodal sample (two overlapping groups), clipped to the conventional 0-100 test-score range
np.random.seed(42)
scores = np.concatenate([np.random.normal(45, 8, 300), np.random.normal(72, 10, 200)])
df = pd.DataFrame({SCORE: np.clip(scores, 0, 100)})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
values = df[SCORE].dropna().to_numpy()

# Histogram bins as density
hist, bin_edges = np.histogram(values, bins=30, density=True)
hist_df = pd.DataFrame(
    {
        "bin_start": bin_edges[:-1],
        "bin_end": bin_edges[1:],
        DENSITY: hist,
        "base": 0.0,
        "bin_label": [f"{s:.1f}–{e:.1f}" for s, e in zip(bin_edges[:-1], bin_edges[1:], strict=True)],
    }
)

# KDE on the same density scale
kde = gaussian_kde(values, bw_method="scott")
x_kde = np.linspace(values.min() - 5, values.max() + 5, 200)
kde_df = pd.DataFrame({SCORE: x_kde, DENSITY: kde(x_kde)})

# Histogram bars using Imprint brand color, softly rounded for a less blocky feel
histogram = (
    alt.Chart(hist_df)
    .mark_bar(opacity=0.6, color=BRAND, cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
    .encode(
        x=alt.X("bin_start", type="quantitative", title=SCORE, scale=alt.Scale(zero=False)),
        x2="bin_end",
        y=alt.Y(DENSITY.translate(ESCAPE), type="quantitative", title=DENSITY),
        y2="base",
        tooltip=[
            alt.Tooltip("bin_label", type="nominal", title="Score range"),
            alt.Tooltip(DENSITY.translate(ESCAPE), type="quantitative", title=DENSITY, format=".4f"),
        ],
    )
)

# KDE line using Imprint position 2, monotone interpolation for a smoother contrast to the discrete bars
kde_line = (
    alt.Chart(kde_df)
    .mark_line(color=ACCENT, strokeWidth=4, interpolate="monotone")
    .encode(
        x=alt.X(SCORE.translate(ESCAPE), type="quantitative", title=SCORE),
        y=alt.Y(DENSITY.translate(ESCAPE), type="quantitative", title=DENSITY),
        tooltip=[
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE, format=".1f"),
            alt.Tooltip(DENSITY.translate(ESCAPE), type="quantitative", title="KDE density", format=".4f"),
        ],
    )
)

# Combine and configure with theme-adaptive styling
# "fit" makes width/height the whole chart, so the PNG saves at 3200x1800
chart = (
    (histogram + kde_line)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("histogram-kde · python · altair · anyplot.ai", fontSize=18),
    )
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelFontSize=12,
        labelColor=INK_SOFT,
        titleFontSize=14,
        titleColor=INK,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
)

# Save PNG and HTML with theme suffix
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas safety net: scale an overshoot down, pad a shortfall, never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
