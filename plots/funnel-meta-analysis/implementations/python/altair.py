"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import importlib
import os
import sys

import numpy as np
import pandas as pd
from PIL import Image


# Drop script directory from sys.path so `altair` resolves the package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
COLOR_WITHIN = IMPRINT_PALETTE[0]  # brand green: studies within the funnel (typical)
COLOR_OUTSIDE = IMPRINT_PALETTE[4]  # matte red: studies outside the funnel (potential bias)
COLOR_FUNNEL = IMPRINT_PALETTE[2]  # blue: funnel and pooled effect (reference structure)

# Constants
NULL_EFFECT = 0.0  # no effect on the log odds ratio scale
Z_95 = 1.96  # pseudo 95% confidence limits: pooled effect +/- 1.96 * SE
WITHIN = "Within funnel"
OUTSIDE = "Outside funnel"

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Log odds ratio"  # role: effect_size
SE = "Standard error"  # role: std_error
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# 15 randomized controlled trials comparing drug vs placebo (log odds ratios)
df = pd.DataFrame(
    {
        STUDY: [
            "Adams 2016",
            "Baker 2017",
            "Chen 2017",
            "Davis 2018",
            "Evans 2018",
            "Foster 2019",
            "Garcia 2019",
            "Harris 2020",
            "Ibrahim 2020",
            "Jones 2021",
            "Klein 2021",
            "Lopez 2022",
            "Mitchell 2022",
            "Nelson 2023",
            "O'Brien 2023",
        ],
        EFFECT: [
            -0.52,
            -0.31,
            -0.85,
            -0.45,
            -0.08,
            -0.62,
            -0.38,
            -0.55,
            -0.41,
            -0.28,
            -0.78,
            -0.33,
            -0.48,
            -0.25,
            -1.05,
        ],
        SE: [0.18, 0.12, 0.24, 0.15, 0.10, 0.22, 0.14, 0.20, 0.16, 0.11, 0.21, 0.13, 0.17, 0.09, 0.28],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
EFFECT_F, SE_F, REGION_F = EFFECT.translate(ESCAPE), SE.translate(ESCAPE), REGION.translate(ESCAPE)

# Pooled effect (inverse-variance weighted mean) and funnel membership
weight = 1.0 / df[SE] ** 2
summary_effect = (weight * df[EFFECT]).sum() / weight.sum()
inside = (df[EFFECT] - summary_effect).abs() <= Z_95 * df[SE]
df["Weight"] = weight / weight.max()
df[REGION] = np.where(inside, WITHIN, OUTSIDE)

# Funnel limits: two straight lines from SE = 0 to a little past the largest SE
se_max = df[SE].max() * 1.07
funnel_df = pd.DataFrame({"se": [0.0, se_max]})
funnel_df["lower"] = summary_effect - Z_95 * funnel_df["se"]
funnel_df["upper"] = summary_effect + Z_95 * funnel_df["se"]

x_lo = min(funnel_df["lower"].min(), df[EFFECT].min(), NULL_EFFECT)
x_hi = max(funnel_df["upper"].max(), df[EFFECT].max(), NULL_EFFECT)
x_pad = (x_hi - x_lo) * 0.04
x_scale = alt.Scale(domain=[x_lo - x_pad, x_hi + x_pad], nice=False)
y_scale = alt.Scale(domain=[se_max, 0], nice=False)  # inverted: most precise studies on top

# Funnel interior as a light fill between the two limits
funnel_area = (
    alt.Chart(funnel_df)
    .mark_area(opacity=0.07, color=COLOR_FUNNEL, orient="horizontal")
    .encode(y=alt.Y("se:Q", scale=y_scale), x=alt.X("lower:Q", scale=x_scale), x2="upper:Q")
)

# Funnel limits (dashed diagonals)
funnel_lines = [
    alt.Chart(funnel_df)
    .mark_line(color=COLOR_FUNNEL, strokeDash=[6, 3], strokeWidth=2)
    .encode(x=alt.X(f"{side}:Q", scale=x_scale), y=alt.Y("se:Q", scale=y_scale))
    for side in ("lower", "upper")
]

# Pooled effect (solid) and null effect (dashed grey)
summary_line = (
    alt.Chart(pd.DataFrame({"x": [summary_effect]}))
    .mark_rule(color=COLOR_FUNNEL, strokeWidth=2.5, opacity=0.8)
    .encode(x=alt.X("x:Q", scale=x_scale))
)
null_line = (
    alt.Chart(pd.DataFrame({"x": [NULL_EFFECT]}))
    .mark_rule(color=INK_MUTED, strokeDash=[8, 4], strokeWidth=1.5, opacity=0.8)
    .encode(x=alt.X("x:Q", scale=x_scale))
)

# Direct names of the two vertical lines, right of each line at the bottom of the funnel
line_labels = (
    alt.Chart(
        pd.DataFrame(
            {
                "x": [summary_effect, NULL_EFFECT],
                "se": [se_max, se_max],
                "label": [f"Pooled effect ({summary_effect:.2f})", "No effect (0)"],
            }
        )
    )
    .mark_text(align="left", baseline="bottom", dx=6, dy=-6, fontSize=11, color=INK)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("se:Q", scale=y_scale), text="label:N")
)

# Study points: color and shape (redundant, for color-vision safety), size by inverse-variance weight
region_domain = [WITHIN, OUTSIDE]
points = (
    alt.Chart(df)
    .mark_point(filled=True, stroke=PAGE_BG, strokeWidth=1.5, opacity=0.95)
    .encode(
        x=alt.X(EFFECT_F, type="quantitative", title=EFFECT, scale=x_scale),
        y=alt.Y(SE_F, type="quantitative", title=SE, scale=y_scale),
        color=alt.Color(
            REGION_F,
            type="nominal",
            scale=alt.Scale(domain=region_domain, range=[COLOR_WITHIN, COLOR_OUTSIDE]),
            legend=alt.Legend(title=None, orient="top-right", labelFontSize=11, symbolSize=120),
        ),
        shape=alt.Shape(
            REGION_F, type="nominal", scale=alt.Scale(domain=region_domain, range=["circle", "diamond"]), legend=None
        ),
        size=alt.Size("Weight:Q", scale=alt.Scale(range=[160, 520]), legend=None),
        tooltip=[
            alt.Tooltip(STUDY.translate(ESCAPE), type="nominal", title=STUDY),
            alt.Tooltip(EFFECT_F, type="quantitative", title=EFFECT, format=".2f"),
            alt.Tooltip(SE_F, type="quantitative", title=SE, format=".3f"),
            alt.Tooltip(REGION_F, type="nominal", title=REGION),
        ],
    )
)

n_outside = int((~inside).sum())
chart = (
    alt.layer(funnel_area, *funnel_lines, null_line, summary_line, points, line_labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "funnel-meta-analysis · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle=f"Asymmetry suggests publication bias — {n_outside} red points fall outside the 95% pseudo-confidence funnel",
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=12,
        titleColor=INK,
        labelColor=INK_SOFT,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
    )
    .configure_legend(
        padding=8, cornerRadius=4, fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, labelFontSize=11
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad-only to the exact canvas target (3200 x 1800 landscape); never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
