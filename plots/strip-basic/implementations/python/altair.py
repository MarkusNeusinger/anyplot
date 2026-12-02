"""anyplot.ai
strip-basic: Basic Strip Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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

# Imprint palette: position 1 for the points, position 2 for the mean ticks
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
JITTER_WIDTH = 0.27  # standard deviation of the sideways jitter, in category-band units
JITTER = "Jitter"  # name of the layout column that holds the sideways offsets

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Response Score (0–100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
distributions = {"Engineering": (75, 10), "Marketing": (68, 15), "Sales": (72, 12), "Support": (65, 18)}
rows = []
for dept, (mean, std) in distributions.items():
    n = np.random.randint(35, 50)
    for score in np.clip(np.random.normal(mean, std, n), 20, 100):
        rows.append({DEPARTMENT: dept, SCORE: score})
df = pd.DataFrame(rows)
df[JITTER] = np.random.normal(0, JITTER_WIDTH, len(df))  # seeded, so both themes draw the same positions

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept_field = DEPARTMENT.translate(ESCAPE)
score_field = SCORE.translate(ESCAPE)

means = df.groupby(DEPARTMENT, sort=False)[SCORE].mean().reset_index()
means["Label"] = "Group mean"

strip = (
    alt.Chart(df)
    .mark_circle(size=70, opacity=0.55, color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(dept_field, type="nominal", title=DEPARTMENT, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(
            score_field,
            type="quantitative",
            title=SCORE,
            scale=alt.Scale(domain=[df[SCORE].min() - 5, df[SCORE].max() + 5]),
        ),
        xOffset=alt.XOffset(JITTER, type="quantitative"),
        tooltip=[
            alt.Tooltip(dept_field, type="nominal", title=DEPARTMENT),
            alt.Tooltip(score_field, type="quantitative", title=SCORE, format=".1f"),
        ],
    )
)

mean_ticks = (
    alt.Chart(means)
    .mark_tick(thickness=3, size=60)
    .encode(
        x=alt.X(dept_field, type="nominal", sort=None),
        y=alt.Y(score_field, type="quantitative"),
        stroke=alt.Stroke(
            "Label:N",
            scale=alt.Scale(domain=["Group mean"], range=[IMPRINT_PALETTE[1]]),
            legend=alt.Legend(
                title=None,
                orient="top-right",
                labelFontSize=10,
                symbolType="stroke",
                symbolStrokeWidth=3,
                symbolSize=200,
            ),
        ),
        tooltip=[alt.Tooltip(score_field, type="quantitative", title="Group mean", format=".1f")],
    )
)

chart = (
    alt.layer(strip, mean_ticks)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("strip-basic · python · altair · anyplot.ai", fontSize=16),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, labelColor=INK_SOFT, titleColor=INK, titleFontSize=10)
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
