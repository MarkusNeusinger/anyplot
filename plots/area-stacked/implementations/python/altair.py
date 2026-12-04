"""anyplot.ai
area-stacked: Stacked Area Chart
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns
MONTH = "Month"  # role: x
SERIES = ["Software", "Hardware", "Services", "Support"]  # role: y
CATEGORY = "Product Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
rng = np.random.default_rng(42)
months = pd.date_range("2023-01", periods=24, freq="MS")
starts = {"Software": (120, 5, 20), "Hardware": (80, 4, 15), "Services": (50, 3, 10), "Support": (30, 2, 5)}
series = {
    name: np.maximum(start + np.cumsum(rng.standard_normal(len(months)) * step), floor)
    for name, (start, step, floor) in starts.items()
}
df = pd.DataFrame({MONTH: months, **{name: series[name] for name in SERIES}})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
REVENUE = "Revenue ($ thousands)"
df = df.melt(id_vars=MONTH, value_vars=SERIES, var_name=CATEGORY, value_name=REVENUE)
x_field, y_field, c_field = (c.translate(ESCAPE) for c in (MONTH, REVENUE, CATEGORY))

# Stack order by size: the largest category (highest mean) at the bottom
category_order = df.groupby(CATEGORY)[REVENUE].mean().sort_values(ascending=False).index.tolist()
df["Stack order"] = df[CATEGORY].map({name: i for i, name in enumerate(category_order)})
colors = IMPRINT_PALETTE[: len(category_order)]
# Subtle back-to-front opacity gradient (bottom layer softer, top layer crisper)
opacities = np.linspace(0.80, 0.95, len(category_order)).tolist()

# Total revenue per month, drawn as a dashed trace along the top of the stack
totals = df.groupby(MONTH, as_index=False)[REVENUE].sum()
peak = totals.loc[totals[REVENUE].idxmax()]
annotation = pd.DataFrame(
    {MONTH: [peak[MONTH]], REVENUE: [peak[REVENUE]], "Label": [f"Peak total: ${peak[REVENUE]:.0f}k"]}
)

area_chart = (
    alt.Chart(df)
    .mark_area(line=alt.MarkConfig(strokeWidth=1.5))
    .encode(
        x=alt.X(
            x_field,
            type="temporal",
            title=MONTH,
            axis=alt.Axis(format="%b %Y", labelAngle=-45, labelColor=INK_SOFT, titleColor=INK, grid=False),
        ),
        y=alt.Y(
            y_field,
            type="quantitative",
            title=REVENUE,
            stack="zero",
            axis=alt.Axis(labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.12),
        ),
        color=alt.Color(
            c_field,
            type="nominal",
            title=[CATEGORY, "ordered by size"],
            scale=alt.Scale(domain=category_order, range=colors),
            legend=alt.Legend(
                titleFontWeight="bold",
                orient="right",
                symbolSize=80,
                symbolStrokeWidth=0,
                labelOffset=4,
                rowPadding=6,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        opacity=alt.Opacity(
            c_field, type="nominal", scale=alt.Scale(domain=category_order, range=opacities), legend=None
        ),
        order=alt.Order("Stack order", type="quantitative", sort="ascending"),
        tooltip=[
            alt.Tooltip(x_field, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(c_field, type="nominal", title=CATEGORY),
            alt.Tooltip(y_field, type="quantitative", title=REVENUE, format=".1f"),
        ],
    )
)

total_line = (
    alt.Chart(totals)
    .mark_line(color=INK, strokeDash=[6, 3], strokeWidth=2, opacity=0.5)
    .encode(
        x=alt.X(x_field, type="temporal"),
        y=alt.Y(y_field, type="quantitative"),
        tooltip=[
            alt.Tooltip(x_field, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(y_field, type="quantitative", title="Total revenue ($ thousands)", format=".1f"),
        ],
    )
)

# Point + label marking the peak of the total
peak_point = (
    alt.Chart(annotation)
    .mark_point(shape="circle", size=60, filled=True, color=INK, opacity=0.9)
    .encode(x=alt.X(x_field, type="temporal"), y=alt.Y(y_field, type="quantitative"))
)
peak_text = (
    alt.Chart(annotation)
    .mark_text(align="left", dx=10, dy=-10, fontSize=10, fontWeight="bold", color=INK)
    .encode(x=alt.X(x_field, type="temporal"), y=alt.Y(y_field, type="quantitative"), text="Label:N")
)

chart = (
    alt.layer(area_chart, total_line, peak_point, peak_text)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("area-stacked · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, labelFontSize=10, titleFontSize=12)
    .configure_legend(labelFontSize=10, titleFontSize=10)
    .configure_view(stroke=None, fill=PAGE_BG)
)

# Save as PNG. Target: 3200 x 1800 (landscape).
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) to the exact canonical canvas if vl-convert lands off target
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save as HTML for interactivity
chart.interactive().save(f"plot-{THEME}.html")
