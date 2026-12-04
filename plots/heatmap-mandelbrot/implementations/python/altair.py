""" anyplot.ai
heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
Library: altair 6.3.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (all eight positions); the continuous Imprint field ramp below carries the escape counts
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, IMPRINT_PALETTE[0]), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, IMPRINT_PALETTE[0]), (1.0, "#CDD9FF")]
)

# Constants
INTERIOR = "#000000"  # points that never escape: one solid color on both themes
CELL_OVERLAP = 0.5  # each cell reaches this share of a step into its neighbours, so no seam shows

# Column names of the pixel table built in the Data block
REAL = "Real (Re)"
IMAGINARY = "Imaginary (Im)"
ITERATIONS = "Escape iterations"

# Data: replace this block with your own grid, one row per pixel; ITERATIONS is NaN where c never escapes
x_min, x_max = -2.9, 1.45  # window width matched to the view ratio so both axes share one scale on the landscape canvas
y_min, y_max = -1.25, 1.25
max_iter = 100
step = 0.005
real = np.arange(x_min, x_max, step)
imag = np.arange(y_min, y_max, step)
real_grid, imag_grid = np.meshgrid(real, imag)
c = real_grid + 1j * imag_grid

z = np.zeros_like(c)
smooth_iter = np.full(c.shape, np.nan)
alive = np.ones(c.shape, dtype=bool)
for i in range(max_iter):
    z[alive] = z[alive] ** 2 + c[alive]
    newly_escaped = alive & (np.abs(z) > 2)
    smooth_iter[newly_escaped] = i + 1 - np.log(np.log(np.abs(z[newly_escaped]))) / np.log(2)
    alive &= ~newly_escaped

df = pd.DataFrame({REAL: real_grid.ravel(), IMAGINARY: imag_grid.ravel(), ITERATIONS: smooth_iter.ravel()})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
alt.data_transformers.disable_max_rows()

# Cell size from the grid itself; cells reach a little past their step so neighbours overlap
cell = float(np.diff(np.sort(df[REAL].unique())).min())
df["real_end"] = df[REAL] + cell * (1 + CELL_OVERLAP)
df["imag_end"] = df[IMAGINARY] + cell * (1 + CELL_OVERLAP)
real_domain = [float(df[REAL].min()), float(df["real_end"].max())]
imag_domain = [float(df[IMAGINARY].min()), float(df["imag_end"].max())]
escaped = df.dropna(subset=[ITERATIONS])
inside = df[df[ITERATIONS].isna()]

x_enc = alt.X(
    REAL.translate(ESCAPE), type="quantitative", title=REAL, scale=alt.Scale(domain=real_domain, nice=False, zero=False)
)
y_enc = alt.Y(
    IMAGINARY.translate(ESCAPE),
    type="quantitative",
    title=IMAGINARY,
    scale=alt.Scale(domain=imag_domain, nice=False, zero=False),
)

# Interior layer - one solid color for points inside the set
interior = (
    alt.Chart(inside).mark_rect(color=INTERIOR).encode(x=x_enc, x2=alt.X2("real_end"), y=y_enc, y2=alt.Y2("imag_end"))
)

# Exterior layer - Imprint field ramp over the smooth escape count, one stop per ramp position
lo, hi = escaped[ITERATIONS].min(), escaped[ITERATIONS].max()
exterior = (
    alt.Chart(escaped)
    .mark_rect()
    .encode(
        x=x_enc,
        x2=alt.X2("real_end"),
        y=y_enc,
        y2=alt.Y2("imag_end"),
        color=alt.Color(
            ITERATIONS.translate(ESCAPE),
            type="quantitative",
            title=ITERATIONS,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS],
                range=[col for _, col in SEQ_FIELDS],
                interpolate="rgb",
            ),
            legend=alt.Legend(titleFontSize=10, labelFontSize=10, gradientLength=200, gradientThickness=15),
        ),
        tooltip=[
            alt.Tooltip(REAL.translate(ESCAPE), type="quantitative", title=REAL, format=".4f"),
            alt.Tooltip(IMAGINARY.translate(ESCAPE), type="quantitative", title=IMAGINARY, format=".4f"),
            alt.Tooltip(ITERATIONS.translate(ESCAPE), type="quantitative", title=ITERATIONS, format=".1f"),
        ],
    )
)

title = "heatmap-mandelbrot · python · altair · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

chart = (
    alt.layer(interior, exterior)
    .interactive()
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle=[f"z(n+1) = z(n)² + c  ·  max {max_iter} iterations  ·  escape radius 2"],
            fontSize=title_fontsize,
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
    .configure_title(color=INK)
)

# Save - landscape canvas target: 3200×1800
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
