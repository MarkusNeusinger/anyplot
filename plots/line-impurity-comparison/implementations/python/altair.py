"""anyplot.ai
line-impurity-comparison: Gini Impurity vs Entropy Comparison
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column names
P = "Probability p"  # role: p
IMPURITY = "Impurity measure (normalized)"  # role: extra
MEASURE = "Measure"  # role: extra

GINI_LABEL = "Gini: 2p(1−p)"
ENTROPY_LABEL = "Entropy: −p·log₂(p) − (1−p)·log₂(1−p), scaled to 1"

# Data: odd point count so p = 0.5 is a grid sample and both peaks sit on it
p = np.linspace(0, 1, 201)
gini = 2 * p * (1 - p)
with np.errstate(divide="ignore", invalid="ignore"):
    entropy = -p * np.log2(p) - (1 - p) * np.log2(1 - p)
entropy = np.nan_to_num(entropy, nan=0.0)  # defined as 0 at p = 0 and p = 1
entropy = entropy / entropy.max()

df = pd.DataFrame(
    {
        P: np.tile(p, 2),
        IMPURITY: np.concatenate([gini, entropy]),
        MEASURE: [GINI_LABEL] * len(p) + [ENTROPY_LABEL] * len(p),
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field, y_field, m_field = P.translate(ESCAPE), IMPURITY.translate(ESCAPE), MEASURE.translate(ESCAPE)

# Peaks of each curve, read from the data
peaks = df.loc[df.groupby(MEASURE)[IMPURITY].idxmax()].copy()
peaks["label"] = [f"{name} max = {value:.1f}" for name, value in zip(["Entropy", "Gini"], peaks[IMPURITY], strict=True)]

# Wide form for the band between the curves
df_area = pd.DataFrame({P: p, "gini": gini, "entropy": entropy})

# Title with scaled font size (67-char baseline)
title_text = "line-impurity-comparison · python · altair · anyplot.ai"
n = len(title_text)
title_fontsize = max(11, round(16 * (67 / n if n > 67 else 1.0)))

measures = [GINI_LABEL, ENTROPY_LABEL]
color_scale = alt.Scale(domain=measures, range=IMPRINT_PALETTE[:2])
dash_scale = alt.Scale(domain=measures, range=[[1, 0], [8, 4]])
y_scale = alt.Scale(domain=[0, df[IMPURITY].max() * 1.12])
x_scale = alt.Scale(domain=[df[P].min(), df[P].max()], nice=False)

area_fill = (
    alt.Chart(df_area)
    .mark_area(opacity=0.12, color=IMPRINT_PALETTE[1])
    .encode(x=alt.X(x_field, type="quantitative"), y=alt.Y("gini", type="quantitative"), y2="entropy")
)

lines = (
    alt.Chart(df)
    .mark_line(strokeWidth=4)
    .encode(
        x=alt.X(
            x_field,
            type="quantitative",
            title=P,
            scale=x_scale,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, values=[round(0.1 * i, 1) for i in range(11)]),
        ),
        y=alt.Y(
            y_field,
            type="quantitative",
            title=IMPURITY,
            scale=y_scale,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12),
        ),
        color=alt.Color(
            m_field,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title=None,
                labelFontSize=10,
                orient="top",
                direction="horizontal",
                columns=1,
                padding=8,
                labelLimit=600,
                symbolType="stroke",
                symbolStrokeWidth=4,
                symbolSize=500,
            ),
        ),
        strokeDash=alt.StrokeDash(m_field, type="nominal", scale=dash_scale, legend=None),
    )
)

peak_points = (
    alt.Chart(peaks)
    .mark_point(size=150, filled=True, color=INK, opacity=0.75)
    .encode(x=alt.X(x_field, type="quantitative"), y=alt.Y(y_field, type="quantitative"))
)

# Gini label below its peak, entropy label above its peak; both clear of the curves
peak_text = alt.layer(
    *[
        alt.Chart(peaks.iloc[[i]])
        .mark_text(fontSize=10, fontWeight="bold", color=INK, align="left", dx=12, dy=dy)
        .encode(x=alt.X(x_field, type="quantitative"), y=alt.Y(y_field, type="quantitative"), text="label:N")
        for i, dy in enumerate([-14, 24])
    ]
)

vertical_rule = (
    alt.Chart(pd.DataFrame({P: [peaks[P].iloc[0]]}))
    .mark_rule(strokeDash=[6, 4], strokeWidth=1.5, color=INK_MUTED)
    .encode(x=alt.X(x_field, type="quantitative"))
)

chart = (
    (area_fill + lines + vertical_rule + peak_points + peak_text)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_fontsize, color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.13,
        labelColor=INK_SOFT,
        titleColor=INK,
        domain=False,
    )
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, labelFontSize=10
    )
    .configure_title(color=INK, fontSize=title_fontsize)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
