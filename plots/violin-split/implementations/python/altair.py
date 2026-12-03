""" anyplot.ai
violin-split: Split Violin Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Score (%)"  # role: value
GROUP = "Group"  # role: split_group

# Data: test scores (%) by department, control vs treatment.
# Replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
departments = ["Engineering", "Marketing", "Sales", "HR"]
groups = ["Control", "Treatment"]
mean_sd = {
    "Engineering": ((72, 12), (85, 10)),
    "Marketing": ((68, 15), (78, 12)),
    "Sales": ((75, 14), (80, 11)),
    "HR": ((70, 10), (76, 9)),
}
rows = []
for dept in departments:
    for group, (mean, sd) in zip(groups, mean_sd[dept], strict=True):
        scores = np.clip(np.random.normal(mean, sd, 100), 30, 100)
        rows += [{DEPARTMENT: dept, GROUP: group, SCORE: score} for score in scores]
df = pd.DataFrame(rows)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
dept_field, score_field, group_field = (c.translate(ESCAPE) for c in (DEPARTMENT, SCORE, GROUP))
categories = list(df[DEPARTMENT].unique())
splits = list(df[GROUP].unique())
group_scale = alt.Scale(domain=splits, range=IMPRINT_PALETTE)
y_axis = alt.Axis(title=SCORE, labelFontSize=11, titleFontSize=13, grid=True)
x_axis = alt.Axis(
    title=None,
    values=list(range(len(categories))),
    labelExpr=f"{categories}[datum.value]",
    labelFontSize=12,
    labelPadding=6,
    ticks=False,
    domain=False,
    grid=False,
)
x_scale = alt.Scale(domain=[-0.6, len(categories) - 0.4])
y_scale = alt.Scale(zero=False, nice=False, padding=12)

# Category position and the side of the center line each split group takes
position = f"indexof({categories}, datum['{DEPARTMENT}'])"
side = f"datum['{GROUP}'] === '{splits[0]}' ? -1 : 1"

# Each half ends at its own data range: the density is sampled over the global range, then cut to the group's min-max
extents = (
    df.groupby([DEPARTMENT, GROUP])[SCORE]
    .agg(range_lo="min", range_hi="max")
    .reset_index()
    .assign(key=lambda t: t[DEPARTMENT] + "|" + t[GROUP])
)
group_key = f"datum['{DEPARTMENT}'] + '|' + datum['{GROUP}']"

violin = (
    alt.Chart()
    .transform_density(density=SCORE.translate(ESCAPE), as_=["value", "density"], groupby=[dept_field, group_field])
    .transform_calculate(key=group_key)
    .transform_lookup(lookup="key", from_=alt.LookupData(extents, "key", ["range_lo", "range_hi"]))
    .transform_filter("datum.value >= datum.range_lo && datum.value <= datum.range_hi")
    .transform_joinaggregate(peak="max(density)")
    .transform_calculate(center=position, edge=f"({position}) + ({side}) * 0.44 * datum.density / datum.peak")
    .mark_area(orient="horizontal", opacity=0.75, line=False)
    .encode(
        x=alt.X("edge:Q", scale=x_scale, axis=x_axis),
        x2="center:Q",
        y=alt.Y("value:Q", scale=y_scale, axis=y_axis),
        detail=alt.Detail(dept_field, type="nominal"),
        color=alt.Color(
            group_field,
            type="nominal",
            title=GROUP,
            scale=group_scale,
            legend=alt.Legend(
                orient="right",
                titleFontSize=13,
                labelFontSize=12,
                symbolSize=300,
                symbolOpacity=0.75,
                padding=10,
                offset=12,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                titleColor=INK,
                labelColor=INK_SOFT,
            ),
        ),
    )
)

# Quartile markers: IQR rule and median diamond, each inside the half it describes
quartiles = (
    alt.Chart()
    .transform_aggregate(
        q1=f"q1({SCORE.translate(ESCAPE)})",
        median=f"median({SCORE.translate(ESCAPE)})",
        q3=f"q3({SCORE.translate(ESCAPE)})",
        groupby=[dept_field, group_field],
    )
    .transform_calculate(marker=f"({position}) + ({side}) * 0.07")
    .encode(x=alt.X("marker:Q", scale=x_scale, axis=x_axis))
)
iqr_rule = quartiles.mark_rule(size=3, color=INK).encode(y=alt.Y("q1:Q", scale=y_scale, axis=y_axis), y2="q3:Q")
median_marker = quartiles.mark_point(
    shape="diamond", size=110, filled=True, fill=PAGE_BG, stroke=INK, strokeWidth=2
).encode(y=alt.Y("median:Q", scale=y_scale, axis=y_axis))

chart = (
    alt.layer(violin, iqr_rule, median_marker, data=df)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("violin-split · python · altair · anyplot.ai", fontSize=18),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.12, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK, anchor="middle", offset=12)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
