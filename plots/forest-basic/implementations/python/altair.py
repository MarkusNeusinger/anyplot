"""anyplot.ai
forest-basic: Meta-Analysis Forest Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NULL_EFFECT = 1  # an odds ratio of 1 means no association
POOLED_LABEL = "Pooled estimate"
Z_95 = 1.96  # converts a 95% interval into a standard error on the log scale
AXIS_TICKS = [1, 2, 5, 10]
AXIS_TITLE = "Odds ratio for a giant planet (95% CI)"
POOLED_GAP = 0.6  # extra empty row between the last survey and the diamond
DIAMOND_HALF_HEIGHT = 0.36  # in row units

# Columns: set these to your table's column names
STUDY = "Survey"  # role: study
EFFECT_SIZE = "Odds ratio"  # role: effect_size
CI_LOWER = "CI lower"  # role: ci_lower
CI_UPPER = "CI upper"  # role: ci_upper
WEIGHT = "Weight (%)"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("surveys.csv")
df = pd.DataFrame(
    {
        STUDY: [
            "Halden 2009",
            "Verrin 2011",
            "Oskar 2013",
            "Tamsin 2015",
            "Brevik 2017",
            "Lorne 2019",
            "Maren 2021",
            "Quillon 2022",
        ],
        EFFECT_SIZE: [3.4, 4.6, 2.1, 3.0, 3.8, 2.4, 3.3, 2.6],
        CI_LOWER: [1.89, 2.27, 1.36, 2.19, 1.48, 1.65, 1.98, 2.06],
        CI_UPPER: [6.12, 9.31, 3.23, 4.11, 9.74, 3.48, 5.49, 3.29],
    }
)
# Weights follow from the interval widths: inverse variance of the log odds ratio, as percent
df[WEIGHT] = (
    100
    * (1 / ((np.log(df[CI_UPPER]) - np.log(df[CI_LOWER])) / (2 * Z_95)) ** 2)
    / (1 / ((np.log(df[CI_UPPER]) - np.log(df[CI_LOWER])) / (2 * Z_95)) ** 2).sum()
).round(1)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
STUDY_F, EFFECT_F, LOWER_F, UPPER_F, WEIGHT_F = (
    c.translate(ESCAPE) for c in (STUDY, EFFECT_SIZE, CI_LOWER, CI_UPPER, WEIGHT)
)

# Pooled estimate: fixed-effect inverse-variance mean of the log odds ratios
log_se = (np.log(df[CI_UPPER]) - np.log(df[CI_LOWER])) / (2 * Z_95)
inv_var = 1 / log_se**2
pooled_log = float((np.log(df[EFFECT_SIZE]) * inv_var).sum() / inv_var.sum())
pooled_se = float(inv_var.sum() ** -0.5)
pooled_effect = float(np.exp(pooled_log))
pooled_lower = float(np.exp(pooled_log - Z_95 * pooled_se))
pooled_upper = float(np.exp(pooled_log + Z_95 * pooled_se))

# Rows sit at numeric positions so the diamond can be drawn as a polygon between them
n_rows = len(df)
rows = df.assign(row=np.arange(n_rows, dtype=float))
pooled_row = n_rows + POOLED_GAP
row_labels = [*df[STUDY], POOLED_LABEL]
row_ticks = [*range(n_rows), pooled_row]
label_expr = f"{row_labels!r}[indexof({row_ticks!r}, datum.value)]"

# Diamond as a filled band: zero height at both tips, full height at the pooled value
diamond = pd.DataFrame(
    {
        "vx": [pooled_lower, pooled_effect, pooled_upper],
        "vy": [pooled_row, pooled_row - DIAMOND_HALF_HEIGHT, pooled_row],
        "vy2": [pooled_row, pooled_row + DIAMOND_HALF_HEIGHT, pooled_row],
        STUDY: POOLED_LABEL,
        EFFECT_SIZE: pooled_effect,
        CI_LOWER: pooled_lower,
        CI_UPPER: pooled_upper,
    }
)

x_scale = alt.Scale(
    type="log", domain=[min(df[CI_LOWER].min(), pooled_lower, NULL_EFFECT) * 0.85, df[CI_UPPER].max() * 1.1], nice=False
)
y_scale = alt.Scale(domain=[pooled_row + 0.7, -0.7], nice=False)
x_axis = alt.Axis(values=AXIS_TICKS, format="~g", title=AXIS_TITLE)
y_axis = alt.Axis(values=row_ticks, labelExpr=label_expr, title=None, grid=False, ticks=False, domain=False)

reference_line = (
    alt.Chart(pd.DataFrame({"x": [NULL_EFFECT]}))
    .mark_rule(color=INK_SOFT, strokeDash=[4, 2], strokeWidth=1, opacity=0.8)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=x_axis))
)

ci_lines = (
    alt.Chart(rows)
    .mark_rule(color=IMPRINT_PALETTE[0], strokeWidth=2)
    .encode(
        x=alt.X(LOWER_F, type="quantitative", scale=x_scale, axis=x_axis),
        x2=alt.X2(UPPER_F),
        y=alt.Y("row:Q", scale=y_scale, axis=y_axis),
    )
)

points = (
    alt.Chart(rows)
    .mark_point(filled=True, opacity=1, color=IMPRINT_PALETTE[0], stroke=PAGE_BG, strokeWidth=1)
    .encode(
        x=alt.X(EFFECT_F, type="quantitative", scale=x_scale, axis=x_axis),
        y=alt.Y("row:Q", scale=y_scale, axis=y_axis),
        size=alt.Size(
            WEIGHT_F, type="quantitative", legend=None, scale=alt.Scale(type="linear", zero=True, range=[0, 800])
        ),
        tooltip=[
            alt.Tooltip(STUDY_F, type="nominal", title=STUDY),
            alt.Tooltip(EFFECT_F, type="quantitative", title=EFFECT_SIZE, format=".2f"),
            alt.Tooltip(LOWER_F, type="quantitative", title=CI_LOWER, format=".2f"),
            alt.Tooltip(UPPER_F, type="quantitative", title=CI_UPPER, format=".2f"),
            alt.Tooltip(WEIGHT_F, type="quantitative", title=WEIGHT, format=".1f"),
        ],
    )
)

pooled_diamond = (
    alt.Chart(diamond)
    .mark_area(color=INK, opacity=1, interpolate="linear", line=False)
    .encode(
        x=alt.X("vx:Q", scale=x_scale, axis=x_axis),
        y=alt.Y("vy:Q", scale=y_scale, axis=y_axis),
        y2=alt.Y2("vy2:Q"),
        tooltip=[
            alt.Tooltip(STUDY_F, type="nominal", title="Estimate"),
            alt.Tooltip(EFFECT_F, type="quantitative", title=EFFECT_SIZE, format=".2f"),
            alt.Tooltip(LOWER_F, type="quantitative", title=CI_LOWER, format=".2f"),
            alt.Tooltip(UPPER_F, type="quantitative", title=CI_UPPER, format=".2f"),
        ],
    )
)

TITLE = "Giant Planets and Metal-Rich Stars · forest-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(reference_line, ci_lines, points, pooled_diamond)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=16, anchor="middle"),
    )
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        gridColor=INK,
        gridOpacity=0.10,
    )
    .configure_title(color=INK)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save: render at 4x, then pad (never crop) to the 3200 x 1800 target
TARGET_W, TARGET_H = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
