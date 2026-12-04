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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SERIES = ["Software", "Hardware", "Services", "Support"]  # role: y
CATEGORY = "Product category"  # role: category
REVENUE = "Revenue ($ thousands)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# Example: monthly revenue by product category over two years, one column per series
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
M, R, C = MONTH.translate(ESCAPE), REVENUE.translate(ESCAPE), CATEGORY.translate(ESCAPE)

# Stack order by size: largest category (highest mean revenue) at the bottom
category_order = long_df.groupby(CATEGORY)[REVENUE].mean().sort_values(ascending=False).index.tolist()
plot_df = long_df.assign(stack_rank=long_df[CATEGORY].map({name: i for i, name in enumerate(category_order)}))
# Subtle back-to-front opacity gradient (bottom layer softer, top layer crisper)
opacities = np.linspace(0.80, 0.95, len(category_order)).tolist()

# Total revenue per month: dashed trace along the top of the stack
totals = plot_df.groupby(MONTH, as_index=False)[REVENUE].sum()
peak = totals.loc[[totals[REVENUE].idxmax()]].assign(label="Peak total revenue")

area_chart = (
    alt.Chart(plot_df)
    .mark_area(line=alt.MarkConfig(strokeWidth=1.5))
    .encode(
        x=alt.X(
            M,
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
            R,
            type="quantitative",
            title=REVENUE,
            stack="zero",
            axis=alt.Axis(
                labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.12
            ),
        ),
        color=alt.Color(
            C,
            type="nominal",
            title=[CATEGORY, "ordered by size"],
            scale=alt.Scale(domain=category_order, range=IMPRINT_PALETTE),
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
        opacity=alt.Opacity(C, type="nominal", scale=alt.Scale(domain=category_order, range=opacities), legend=None),
        order=alt.Order("stack_rank", type="quantitative", sort="ascending"),
        tooltip=[
            alt.Tooltip(M, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(C, type="nominal", title=CATEGORY),
            alt.Tooltip(R, type="quantitative", title=REVENUE, format=".1f"),
        ],
    )
)

total_line = (
    alt.Chart(totals)
    .mark_line(color=INK, strokeDash=[6, 3], strokeWidth=2, opacity=0.5)
    .encode(
        x=alt.X(M, type="temporal"),
        y=alt.Y(R, type="quantitative"),
        tooltip=[
            alt.Tooltip(M, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(R, type="quantitative", title="Total " + REVENUE, format=".1f"),
        ],
    )
)

# Callout on the month where the total is highest
peak_point = (
    alt.Chart(peak)
    .mark_point(shape="circle", size=60, filled=True, color=INK, opacity=0.9)
    .encode(x=alt.X(M, type="temporal"), y=alt.Y(R, type="quantitative"))
)
peak_text = (
    alt.Chart(peak)
    .mark_text(align="center", dy=-12, fontSize=10, fontWeight="bold", color=INK)
    .encode(x=alt.X(M, type="temporal"), y=alt.Y(R, type="quantitative"), text="label:N")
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

# Save as PNG. Target: 3200 x 1800 (landscape).
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Safety net: scale an overshoot down and centre on the canonical canvas (never crop)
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
