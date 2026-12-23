""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per cost package in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PROJECT = "Housing project"  # role: category
STAGE = "Cost stage"  # role: group
PACKAGE = "Cost package"  # role: component
COST = "Cost (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("project_costs.csv")
projects = ["Maple Row Townhouses", "Harbor View Apartments", "Elm Street Infill", "Cedar Court Senior Living"]
stages = ["Estimate", "Contract", "Final"]
packages = [
    "Demolition & abatement",
    "Foundations & structure",
    "Envelope & roofing",
    "MEP services",
    "Interior fit-out",
]
costs = {
    "Maple Row Townhouses": [[0.0, 3.2, 2.1, 1.8, 2.6], [0.0, 3.4, 2.2, 1.9, 2.7], [0.0, 3.7, 2.4, 2.2, 2.9]],
    "Harbor View Apartments": [[0.9, 7.8, 4.6, 4.1, 5.2], [1.0, 8.1, 4.9, 4.3, 5.4], [1.4, 8.6, 5.3, 4.8, 5.6]],
    "Elm Street Infill": [[1.2, 2.4, 1.6, 1.3, 1.7], [1.3, 2.5, 1.7, 1.4, 1.8], [1.9, 2.6, 1.8, 1.5, 1.8]],
    "Cedar Court Senior Living": [[0.4, 4.9, 3.0, 3.6, 3.8], [0.4, 5.0, 3.1, 3.7, 3.9], [0.5, 5.2, 3.3, 4.1, 4.0]],
}
df = pd.DataFrame(
    [
        {PROJECT: project, STAGE: stage, PACKAGE: package, COST: value}
        for project in projects
        for stage, values in zip(stages, costs[project], strict=True)
        for package, value in zip(packages, values, strict=True)
    ]
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
project_f, stage_f, package_f, cost_f = (c.translate(ESCAPE) for c in (PROJECT, STAGE, PACKAGE, COST))

package_order = list(pd.unique(df[PACKAGE].dropna()))
segments = df[df[COST] > 0].copy()  # a zero component leaves no segment
segments["stack_order"] = segments[PACKAGE].map({p: i for i, p in enumerate(package_order)})

totals = df.groupby([PROJECT, STAGE], sort=False, as_index=False)[COST].sum(min_count=1)
totals["total_label"] = totals[COST].map(lambda v: f"{v:.1f}")
top = totals[COST].max()

x_enc = alt.X(
    project_f,
    type="nominal",
    title=PROJECT,
    sort=None,
    scale=alt.Scale(paddingInner=0.22, paddingOuter=0.1),
    axis=alt.Axis(labelAngle=0, labelPadding=30, ticks=False, titlePadding=12, labelFontWeight="bold"),
)
x_offset = alt.XOffset(stage_f, type="nominal", sort=None, scale=alt.Scale(paddingInner=0.1))

bars = (
    alt.Chart(segments)
    .mark_bar(stroke=PAGE_BG, strokeWidth=0.8)
    .encode(
        x=x_enc,
        xOffset=x_offset,
        y=alt.Y(
            cost_f, type="quantitative", title=COST, stack="zero", scale=alt.Scale(domain=[0, top * 1.1], nice=False)
        ),
        color=alt.Color(
            package_f,
            type="nominal",
            title=PACKAGE,
            sort=package_order,
            scale=alt.Scale(domain=package_order, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right", symbolType="square", symbolSize=180),
        ),
        order=alt.Order("stack_order", type="quantitative"),
        tooltip=[
            alt.Tooltip(project_f, title=PROJECT),
            alt.Tooltip(stage_f, title=STAGE),
            alt.Tooltip(package_f, title=PACKAGE),
            alt.Tooltip(cost_f, title=COST, format=".1f"),
        ],
    )
)

total_text = (
    alt.Chart(totals)
    .mark_text(baseline="bottom", dy=-4, fontSize=9, color=INK_SOFT)
    .encode(x=x_enc, xOffset=x_offset, y=alt.Y(cost_f, type="quantitative"), text=alt.Text("total_label:N"))
)

stage_labels = (
    alt.Chart(totals)
    .mark_text(baseline="top", dy=6, fontSize=9, color=INK_SOFT)
    .encode(x=x_enc, xOffset=x_offset, y=alt.datum(0), text=alt.Text(stage_f, type="nominal"))
)

title = "Housing Project Cost Growth · bar-stacked-grouped · python · altair · anyplot.ai"
chart = (
    alt.layer(bars, total_text, stage_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), anchor="start", fontWeight=600),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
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
    .configure_axisX(grid=False)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        padding=8,
    )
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
