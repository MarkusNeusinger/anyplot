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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SERIES = ["Software", "Hardware", "Services", "Support"]  # role: y
CATEGORY = "Product category"  # role: category
REVENUE = "Revenue ($ thousands)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
np.random.seed(42)
months = pd.date_range("2023-01", periods=24, freq="MS")
df = pd.DataFrame(
    {
        MONTH: months,
        SERIES[0]: np.maximum(120 + np.cumsum(np.random.randn(24) * 5), 20),
        SERIES[1]: np.maximum(80 + np.cumsum(np.random.randn(24) * 4), 15),
        SERIES[2]: np.maximum(50 + np.cumsum(np.random.randn(24) * 3), 10),
        SERIES[3]: np.maximum(30 + np.cumsum(np.random.randn(24) * 2), 5),
    }
)

# Plot: reads only df and the constants above
long_df = df.melt(id_vars=MONTH, value_vars=SERIES, var_name=CATEGORY, value_name=REVENUE)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
m, r, c = (name.translate(ESCAPE) for name in (MONTH, REVENUE, CATEGORY))

# Stack order: largest average series at the bottom
categories = long_df.groupby(CATEGORY, sort=False)[REVENUE].mean().sort_values(ascending=False).index.tolist()
plot_df = long_df.assign(StackOrder=long_df[CATEGORY].map({name: i for i, name in enumerate(categories)}))
# Subtle back-to-front opacity gradient (bottom layer softer, top layer crisper)
opacities = np.linspace(0.80, 0.95, len(categories)).tolist()

# Total revenue per month and its peak, the callout target
totals = long_df.groupby(MONTH, as_index=False)[REVENUE].sum()
peak = totals.loc[[totals[REVENUE].idxmax()]].assign(Label=lambda t: f"Peak: ${t[REVENUE].iloc[0]:.0f}k")
total_tip = [
    alt.Tooltip(f"{m}:T", title=MONTH, format="%B %Y"),
    alt.Tooltip(f"{r}:Q", title="Total revenue ($ thousands)", format=".1f"),
]

area_chart = (
    alt.Chart(plot_df)
    .mark_area(line=alt.MarkConfig(strokeWidth=1.5))
    .encode(
        x=alt.X(
            m,
            type="temporal",
            title=MONTH,
            axis=alt.Axis(
                labelFontSize=10,
                titleFontSize=12,
                format="%b %Y",
                labelAngle=-45,
                labelColor=INK_SOFT,
                titleColor=INK,
                grid=False,
            ),
        ),
        y=alt.Y(
            r,
            type="quantitative",
            title=REVENUE,
            stack="zero",
            axis=alt.Axis(
                labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.12
            ),
        ),
        color=alt.Color(
            c,
            type="nominal",
            title=[CATEGORY, "largest at bottom"],
            sort=categories,
            scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=10,
                titleFontWeight="bold",
                labelFontSize=10,
                orient="right",
                symbolSize=80,
                symbolStrokeWidth=0,
                labelOffset=4,
                rowPadding=6,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        opacity=alt.Opacity(c, type="nominal", scale=alt.Scale(domain=categories, range=opacities), legend=None),
        order=alt.Order("StackOrder:Q", sort="ascending"),
        tooltip=[
            alt.Tooltip(f"{m}:T", title=MONTH, format="%B %Y"),
            alt.Tooltip(f"{c}:N", title=CATEGORY),
            alt.Tooltip(f"{r}:Q", title=REVENUE, format=".1f"),
        ],
    )
)

# Dashed total-revenue trace along the top of the stack
total_line = (
    alt.Chart(totals)
    .mark_line(color=INK, strokeDash=[6, 3], strokeWidth=2, opacity=0.5)
    .encode(x=alt.X(m, type="temporal"), y=alt.Y(r, type="quantitative"), tooltip=total_tip)
)

# Point + label at the month with the highest total
peak_point = (
    alt.Chart(peak)
    .mark_point(shape="circle", size=60, filled=True, color=INK, opacity=0.9)
    .encode(x=alt.X(m, type="temporal"), y=alt.Y(r, type="quantitative"))
)
peak_text = (
    alt.Chart(peak)
    .mark_text(align="center", dy=-14, fontSize=11, fontWeight="bold", color=INK)
    .encode(x=alt.X(m, type="temporal"), y=alt.Y(r, type="quantitative"), text="Label:N")
)

chart = (
    alt.layer(area_chart, total_line, peak_point, peak_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("area-stacked · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT)
    .configure_view(stroke=None, fill=PAGE_BG)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad (never crop) a shortfall up to the canonical canvas
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.interactive().save(f"plot-{THEME}.html")
