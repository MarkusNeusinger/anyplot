""" anyplot.ai
box-basic: Basic Box Plot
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

# Imprint palette: all eight positions, one per department in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SALARY = "Salary (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("salaries.csv")
np.random.seed(42)
params = {
    "Engineering": (95000, 15000, 80),
    "Marketing": (72000, 12000, 65),
    "Sales": (68000, 18000, 90),
    "HR": (63000, 9000, 55),
    "Finance": (85000, 13000, 70),
}
records = []
for dept, (mean, std, n) in params.items():
    salaries = np.clip(np.random.normal(mean, std, n), 25000, None)
    records.extend({DEPARTMENT: dept, SALARY: round(s, -2)} for s in salaries)
df = pd.DataFrame(records)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
departments = df[DEPARTMENT].unique().tolist()
title = "box-basic · python · altair · anyplot.ai"


# Tooltip expressions per sub-mark: Vega-Lite names each aggregate field "<part>_<value column>"
def money(part):
    return f'format(datum["{part}_{SALARY}"], "$,.0f")'


def tip(rows):
    return {"expr": "{" + ", ".join(f'"{k}": {v}' for k, v in rows.items()) + "}"}


dept = f'datum["{DEPARTMENT}"]'
box_tip = tip({DEPARTMENT: dept, "Median": money("mid_box"), "Q1": money("lower_box"), "Q3": money("upper_box")})
whisker_tip = tip({DEPARTMENT: dept, "Lower whisker": money("lower_whisker"), "Upper whisker": money("upper_whisker")})
outlier_tip = tip({DEPARTMENT: dept, SALARY: f'format(datum["{SALARY}"], "$,.0f")'})

chart = (
    alt.Chart(df)
    .mark_boxplot(
        size=100,
        box={"tooltip": box_tip},
        median={"stroke": "white", "strokeWidth": 3, "tooltip": box_tip},
        rule={"color": INK_SOFT, "strokeWidth": 2, "tooltip": whisker_tip},
        outliers={"size": 100, "strokeWidth": 1.5, "opacity": 0.75, "tooltip": outlier_tip},
    )
    .encode(
        x=alt.X(
            DEPARTMENT.translate(ESCAPE),
            type="nominal",
            title=DEPARTMENT,
            sort=departments,
            axis=alt.Axis(labelAngle=0, titlePadding=10),
        ),
        y=alt.Y(
            SALARY.translate(ESCAPE),
            type="quantitative",
            title=SALARY,
            scale=alt.Scale(zero=False),
            axis=alt.Axis(format="$,.0f", titlePadding=10),
        ),
        color=alt.Color(
            DEPARTMENT.translate(ESCAPE),
            type="nominal",
            title=DEPARTMENT,
            sort=departments,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=None,
        ),
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16, anchor="start", offset=10),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
)

# Save PNG
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas safety net (3200 × 1800): a no-op when the chart already fits
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML
chart.save(f"plot-{THEME}.html")
