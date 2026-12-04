""" anyplot.ai
curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent self-import: this file is named altair.py, so remove its directory
# from sys.path before importing the altair package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p and os.path.abspath(p) != _this_dir]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
COMPLEXITY = "Model Complexity"  # role: model_complexity
BIAS_SQ = "Bias²"  # role: bias_squared
VARIANCE = "Variance"  # role: variance
IRREDUCIBLE = "Irreducible Error"  # role: irreducible_error
TOTAL = "Total Error"  # role: total_error
CURVE = "Curve"  # role: extra
ERROR = "Prediction Error"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
complexity = np.linspace(0.5, 10.0, 80)
bias_sq = 1.1 / (0.4 + complexity * 0.28)
variance = 0.032 * complexity**1.9
irreducible = np.full(complexity.shape, 0.12)
df = pd.DataFrame(
    {
        COMPLEXITY: complexity,
        BIAS_SQ: bias_sq,
        VARIANCE: variance,
        IRREDUCIBLE: irreducible,
        TOTAL: bias_sq + variance + irreducible,
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
curves = [BIAS_SQ, VARIANCE, TOTAL, IRREDUCIBLE]
curve_colors = dict(zip(curves, IMPRINT_PALETTE, strict=False))
curve_dashes = dict(zip(curves, [[1, 0], [2, 3], [8, 3], [2, 3, 8, 3]], strict=True))

long_df = df.melt(id_vars=COMPLEXITY, value_vars=curves, var_name=CURVE, value_name=ERROR)

x_min, x_max = df[COMPLEXITY].min(), df[COMPLEXITY].max()
y_top = df[TOTAL].max() * 1.12
opt_x = df.loc[df[TOTAL].idxmin(), COMPLEXITY]
x_scale = alt.Scale(domain=[x_min, x_max], nice=False)
y_scale = alt.Scale(domain=[0.0, y_top], nice=False)

# Curve labels: anchored at a share of the curve's length, set above or below it by a share of the axis
label_spec = {BIAS_SQ: (0.68, 1), VARIANCE: (0.82, -1), TOTAL: (0.03, 1), IRREDUCIBLE: (0.43, 1)}
label_rows = []
for curve, (share, side) in label_spec.items():
    row = df.iloc[int(share * (len(df) - 1))]
    label_rows.append({"x": row[COMPLEXITY], "y": row[curve] + side * 0.05 * y_top, "text": curve})
label_df = pd.DataFrame(label_rows)

zone_df = pd.DataFrame(
    [
        {"x0": x_min, "x1": opt_x, "text": "← Underfitting", "color": IMPRINT_PALETTE[0]},
        {"x0": opt_x, "x1": x_max, "text": "Overfitting →", "color": IMPRINT_PALETTE[4]},
    ]
)
zone_df["mid"] = (zone_df["x0"] + zone_df["x1"]) / 2
zone_df["y0"] = 0.0
zone_df["y1"] = y_top
zone_df["label_y"] = y_top * 0.93

shade_layers = [
    alt.Chart(zone_df[zone_df["text"] == text])
    .mark_rect(fill=fill, opacity=0.07)
    .encode(
        x=alt.X("x0:Q", scale=x_scale, title=COMPLEXITY),
        x2="x1:Q",
        y=alt.Y("y0:Q", scale=y_scale, title=ERROR),
        y2="y1:Q",
    )
    for text, fill in zip(zone_df["text"], zone_df["color"], strict=True)
]

lines_layer = (
    alt.Chart(long_df)
    .mark_line(strokeWidth=3)
    .encode(
        x=alt.X(COMPLEXITY.translate(ESCAPE), type="quantitative", title=COMPLEXITY, scale=x_scale),
        y=alt.Y(ERROR.translate(ESCAPE), type="quantitative", title=ERROR, scale=y_scale),
        color=alt.Color(
            CURVE.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=curves, range=[curve_colors[c] for c in curves]),
        ),
        strokeDash=alt.StrokeDash(
            CURVE.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=curves, range=[curve_dashes[c] for c in curves]),
        ),
    )
)

opt_rule_layer = (
    alt.Chart(pd.DataFrame({"x": [opt_x]}))
    .mark_rule(strokeDash=[5, 4], strokeWidth=1.5, color=INK_SOFT)
    .encode(x=alt.X("x:Q", scale=x_scale))
)

label_layer = (
    alt.Chart(label_df)
    .mark_text(fontSize=13, align="left", fontWeight="bold")
    .encode(
        x=alt.X("x:Q", scale=x_scale),
        y=alt.Y("y:Q", scale=y_scale),
        text="text:N",
        color=alt.Color("text:N", legend=None, scale=alt.Scale(domain=curves, range=[curve_colors[c] for c in curves])),
    )
)

zone_label_layer = (
    alt.Chart(zone_df)
    .mark_text(fontSize=12, color=INK_MUTED, fontStyle="italic")
    .encode(x=alt.X("mid:Q", scale=x_scale), y=alt.Y("label_y:Q", scale=y_scale), text="text:N")
)

opt_label_df = pd.DataFrame({"x": [opt_x], "y": [y_top * 0.55], "text": ["Optimal"]})
opt_label_layer = (
    alt.Chart(opt_label_df)
    .mark_text(fontSize=12, align="left", dx=6, color=INK_SOFT)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="text:N")
)

formula_df = pd.DataFrame(
    {"x": [(x_min + x_max) / 2], "y": [y_top * 0.8], "text": [f"{TOTAL} = {BIAS_SQ} + {VARIANCE} + {IRREDUCIBLE}"]}
)
formula_layer = (
    alt.Chart(formula_df)
    .mark_text(fontSize=13, color=INK_SOFT)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="text:N")
)

chart = (
    alt.layer(*shade_layers, lines_layer, opt_rule_layer, label_layer, zone_label_layer, opt_label_layer, formula_layer)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.TitleParams(
            text="curve-bias-variance-tradeoff · python · altair · anyplot.ai", fontSize=16, color=INK
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        labelFontSize=11,
        titleColor=INK,
        titleFontSize=13,
    )
    .configure_axisX(grid=False)
)

# Save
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
