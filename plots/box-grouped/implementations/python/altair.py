""" anyplot.ai
box-grouped: Grouped Box Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
EXPERIENCE = "Experience Level"  # role: subcategory
SCORE = "Performance Score (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
departments = ["Engineering", "Sales", "Marketing", "Support"]
experience_levels = ["Junior", "Mid", "Senior"]
distributions = {
    ("Engineering", "Junior"): (65, 12),
    ("Engineering", "Mid"): (75, 10),
    ("Engineering", "Senior"): (85, 8),
    ("Sales", "Junior"): (55, 15),
    ("Sales", "Mid"): (70, 12),
    ("Sales", "Senior"): (80, 10),
    ("Marketing", "Junior"): (60, 14),
    ("Marketing", "Mid"): (72, 11),
    ("Marketing", "Senior"): (82, 9),
    ("Support", "Junior"): (58, 13),
    ("Support", "Mid"): (68, 12),
    ("Support", "Senior"): (78, 10),
}
rows = []
for dept in departments:
    for exp in experience_levels:
        mean, std = distributions[(dept, exp)]
        values = np.random.normal(mean, std, 50)
        if np.random.random() > 0.5:
            values = np.append(values, [mean + 3.5 * std, mean - 3 * std])
        values = np.clip(values, 0, 100)
        rows.extend({DEPARTMENT: dept, EXPERIENCE: exp, SCORE: v} for v in values)
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept_field, exp_field, score_field = (c.translate(ESCAPE) for c in (DEPARTMENT, EXPERIENCE, SCORE))

# Order departments by the median of the last experience level, best to worst
levels = df[EXPERIENCE].drop_duplicates().tolist()
dept_order = (
    df[df[EXPERIENCE] == levels[-1]].groupby(DEPARTMENT)[SCORE].median().sort_values(ascending=False).index.tolist()
)

chart = (
    alt.Chart(df)
    .mark_boxplot(
        size=38,
        median={"stroke": INK, "strokeWidth": 2},
        outliers={"size": 40, "strokeWidth": 2, "opacity": 1, "strokeOpacity": 1},
        rule={"color": INK_SOFT, "strokeWidth": 2},
    )
    .encode(
        x=alt.X(
            dept_field,
            type="nominal",
            title=DEPARTMENT,
            sort=dept_order,
            axis=alt.Axis(labelFontSize=11, titleFontSize=12, labelAngle=0),
        ),
        xOffset=alt.XOffset(exp_field, type="nominal", sort=levels),
        y=alt.Y(
            score_field,
            type="quantitative",
            title=SCORE,
            scale=alt.Scale(zero=False),
            axis=alt.Axis(labelFontSize=10, titleFontSize=12),
        ),
        color=alt.Color(
            exp_field,
            type="nominal",
            title=EXPERIENCE,
            sort=levels,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=10, labelFontSize=10, symbolSize=100),
        ),
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), title=DEPARTMENT),
            alt.Tooltip(exp_field, title=EXPERIENCE),
            alt.Tooltip(score_field, title=SCORE),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="box-grouped · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure(tooltipFormat={"numberFormat": ".2~f"})
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=None, labelColor=INK_SOFT, titleColor=INK)
)

# Save as PNG and HTML with theme-suffixed filenames
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Canvas contract: scale an overshoot down and centre on the target canvas (never crop)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
