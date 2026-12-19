"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
CORRELATION = "Correlation"  # legend title and value field of the long table
STRONG = 0.6  # |r| above this gets an ink outline
DARK_CELL = 0.8  # |r| from here the cell is dark enough for inverted text

# Columns: set these to your variable names, one column of df per variable
METRICS = ["Revenue", "Profit", "Expenses", "Employees", "Market Cap", "Debt", "Assets", "R&D Spend"]  # role: variable_
AXIS_TITLE = "Financial Metrics"

# Data: replace this block with your own observations, for example df = pd.read_csv("metrics.csv")
# 400 quarterly observations from a latent-factor model ("company scale", "profitability",
# "leverage") so relationships read as economically sensible: bigger companies have more
# Revenue/Expenses/Employees/Assets (scale), Profit tracks Market Cap (profitability), and
# Debt scales with leverage independent of profitability.
rng = np.random.default_rng(42)
loadings = np.array(
    [
        [0.82, 0.15, 0.00],  # Revenue
        [0.20, 0.85, -0.10],  # Profit
        [0.84, -0.15, 0.05],  # Expenses
        [0.65, 0.05, 0.00],  # Employees
        [0.35, 0.82, -0.10],  # Market Cap
        [0.10, -0.80, 0.70],  # Debt
        [0.72, 0.10, 0.42],  # Assets
        [0.42, 0.15, 0.00],  # R&D Spend
    ]
)
factors = rng.standard_normal((400, 3))
noise = rng.standard_normal((400, len(METRICS))) * np.sqrt(0.30 + 0.15 * rng.random(len(METRICS)))
df = pd.DataFrame(factors @ loadings.T + noise, columns=METRICS)

# Plot: reads only df and the constants above
correlation = df.corr()  # pairwise Pearson, fixed -1..1 by construction
labels = list(correlation.columns)
n = len(labels)
ROW, COL = "row", "column"

# Long format for Altair, masking the upper triangle to avoid redundancy
long = pd.DataFrame(
    [
        {ROW: labels[i], COL: labels[j], CORRELATION: round(correlation.iloc[i, j], 2)}
        for i in range(n)
        for j in range(n)
        if i >= j
    ]
)

# Highlight strong correlations with an ink outline for visual hierarchy
strong = f"abs(datum['{CORRELATION}']) > {STRONG}"
# Cells dark enough to need inverted text on the light page
dark_cell = f"abs(datum['{CORRELATION}']) >= {DARK_CELL}"

title = "heatmap-correlation · python · altair · anyplot.ai"
title_fontsize = round(16 * (67 / len(title) if len(title) > 67 else 1.0))

base = alt.Chart(long).encode(
    x=alt.X(
        COL,
        type="nominal",
        title=AXIS_TITLE,
        sort=labels,
        axis=alt.Axis(
            labelAngle=-40,
            labelFontSize=12,
            labelColor=INK_SOFT,
            titleColor=INK,
            titleFontSize=13,
            titleFontWeight="bold",
            grid=False,
        ),
    ),
    y=alt.Y(
        ROW,
        type="nominal",
        title=AXIS_TITLE,
        sort=labels,
        axis=alt.Axis(
            labelFontSize=12, labelColor=INK_SOFT, titleColor=INK, titleFontSize=13, titleFontWeight="bold", grid=False
        ),
    ),
)

# Heatmap cells: Imprint diverging colormap centered on zero, fixed -1..1 domain
heatmap = base.mark_rect().encode(
    color=alt.Color(
        CORRELATION,
        type="quantitative",
        scale=alt.Scale(domain=[-1, 1], range=["#AE3030", PAGE_BG, "#4467A3"], domainMid=0, interpolate="rgb"),
        legend=alt.Legend(
            title=CORRELATION,
            titleFontSize=13,
            titleColor=INK,
            labelFontSize=12,
            labelColor=INK_SOFT,
            orient="top-right",  # inside the view, over the masked upper triangle
            gradientLength=180,
            gradientThickness=14,
            padding=8,
            fillColor=ELEVATED_BG,
            strokeColor=INK_SOFT,
        ),
    ),
    stroke=alt.condition(strong, alt.value(INK), alt.value(PAGE_BG)),
    strokeWidth=alt.condition(strong, alt.value(2.5), alt.value(1)),
    tooltip=[
        alt.Tooltip(COL, type="nominal", title="X Variable"),
        alt.Tooltip(ROW, type="nominal", title="Y Variable"),
        alt.Tooltip(CORRELATION, type="quantitative", title=CORRELATION, format=".3f"),
    ],
)

# Correlation value annotations, with contrast-aware text color per cell
text = base.mark_text(fontSize=12, fontWeight="bold").encode(
    text=alt.Text(CORRELATION, type="quantitative", format=".2f"),
    color=alt.condition(dark_cell, alt.value(PAGE_BG if THEME == "light" else INK), alt.value(INK)),
)

chart = (
    (heatmap + text)
    .properties(
        background=PAGE_BG,
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=title_fontsize, fontWeight="bold", anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
)

# Hard target: 2400 x 2400 (square). See prompts/library/altair.md "Canvas".
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
