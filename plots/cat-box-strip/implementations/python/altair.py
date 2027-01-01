""" anyplot.ai
cat-box-strip: Box Plot with Strip Overlay
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column names
DEPARTMENT = "Department"  # role: category
QUALITY_SCORE = "Quality Score"  # role: value

# Data: product quality scores across departments
np.random.seed(42)
engineering = np.random.normal(85, 6, 40)  # higher scores, tight distribution
marketing = np.append(np.random.normal(72, 12, 35), [45, 48, 98])  # wider spread plus outliers
sales = np.append(np.random.normal(65, 10, 45), [35, 92, 95])  # lower scores plus outliers
support = np.concatenate([np.random.normal(60, 8, 20), np.random.normal(80, 5, 25)])  # bimodal

groups = {"Engineering": engineering, "Marketing": marketing, "Sales": sales, "Support": support}
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(list(groups), [len(v) for v in groups.values()]),
        QUALITY_SCORE: np.clip(np.concatenate(list(groups.values())), 30, 100),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept_field = DEPARTMENT.translate(ESCAPE)
score_field = QUALITY_SCORE.translate(ESCAPE)

# Seeded sideways jitter in band units (layout only; values stay on the value axis)
plot_df = df.assign(jitter=np.random.default_rng(7).uniform(-1, 1, len(df)))

x_axis = alt.Axis(labelAngle=0, labelFontSize=11, titleFontSize=12)
y_axis = alt.Axis(labelFontSize=11, titleFontSize=12)
y_scale = alt.Scale(domain=[df[QUALITY_SCORE].min() - 5, df[QUALITY_SCORE].max() + 5], zero=False)

boxplot = (
    alt.Chart(plot_df)
    .mark_boxplot(
        size=70,
        color=IMPRINT_PALETTE[0],
        extent=1.5,
        median={"color": INK, "strokeWidth": 3},
        rule={"color": INK_SOFT},
        box={"fill": IMPRINT_PALETTE[0], "fillOpacity": 0.3, "stroke": IMPRINT_PALETTE[0], "strokeWidth": 1.5},
        outliers=False,
    )
    .encode(
        x=alt.X(dept_field, type="nominal", title=DEPARTMENT, sort=None, axis=x_axis),
        y=alt.Y(score_field, type="quantitative", title=QUALITY_SCORE, scale=y_scale, axis=y_axis),
        tooltip=alt.value(None),
    )
)

# Invisible bar over each box (whisker to whisker) that carries the rounded summary for the hover box
whisker_stats = (
    alt.Chart(plot_df)
    .transform_aggregate(
        q1=f"q1({score_field})",
        median=f"median({score_field})",
        q3=f"q3({score_field})",
        low=f"min({score_field})",
        high=f"max({score_field})",
        groupby=[dept_field],
    )
    .mark_bar(size=80, opacity=0)
    .encode(
        x=alt.X(dept_field, type="nominal", sort=None),
        y=alt.Y("low", type="quantitative"),
        y2="high",
        tooltip=[
            alt.Tooltip(dept_field, type="nominal", title=DEPARTMENT),
            alt.Tooltip("high", type="quantitative", title="Max " + QUALITY_SCORE, format=".1f"),
            alt.Tooltip("q3", type="quantitative", title="Q3 " + QUALITY_SCORE, format=".1f"),
            alt.Tooltip("median", type="quantitative", title="Median " + QUALITY_SCORE, format=".1f"),
            alt.Tooltip("q1", type="quantitative", title="Q1 " + QUALITY_SCORE, format=".1f"),
            alt.Tooltip("low", type="quantitative", title="Min " + QUALITY_SCORE, format=".1f"),
        ],
    )
)

strip = (
    alt.Chart(plot_df)
    .mark_circle(size=22, color=IMPRINT_PALETTE[0], opacity=0.6)
    .encode(
        x=alt.X(dept_field, type="nominal", sort=None),
        xOffset=alt.XOffset("jitter", type="quantitative", scale=alt.Scale(domain=[-2.6, 2.6])),
        y=alt.Y(score_field, type="quantitative"),
        tooltip=[
            alt.Tooltip(dept_field, type="nominal", title=DEPARTMENT),
            alt.Tooltip(score_field, type="quantitative", title=QUALITY_SCORE, format=".1f"),
        ],
    )
)

chart = (
    alt.layer(boxplot, whisker_stats, strip)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("cat-box-strip · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_axis(
        gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK, domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Centre on the canonical canvas if the render is off size (never crop)
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
