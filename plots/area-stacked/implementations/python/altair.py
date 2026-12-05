""" anyplot.ai
area-stacked: Stacked Area Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
OPACITY_BOTTOM, OPACITY_TOP = 0.80, 0.95  # fills run from softer (bottom layer) to crisper (top layer)

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
SERIES = ["Software", "Hardware", "Services", "Support"]  # role: y
CATEGORY = "Product category"  # role: category
REVENUE = "Revenue ($ thousands)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
np.random.seed(42)
df = pd.DataFrame(
    {
        MONTH: pd.date_range("2023-01", periods=24, freq="MS"),
        SERIES[0]: np.maximum(120 + np.cumsum(np.random.randn(24) * 5), 20),
        SERIES[1]: np.maximum(80 + np.cumsum(np.random.randn(24) * 4), 15),
        SERIES[2]: np.maximum(50 + np.cumsum(np.random.randn(24) * 3), 10),
        SERIES[3]: np.maximum(30 + np.cumsum(np.random.randn(24) * 2), 5),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
f_month, f_revenue, f_category = (c.translate(ESCAPE) for c in (MONTH, REVENUE, CATEGORY))

# Long form for stacking; stack order by overall size: largest at the bottom (rank 0)
stack_df = df.melt(id_vars=MONTH, value_vars=SERIES, var_name=CATEGORY, value_name=REVENUE)
categories = df[SERIES].sum().sort_values(ascending=False).index.tolist()
RANK = "Stack rank"
stack_df[RANK] = stack_df[CATEGORY].map({c: i for i, c in enumerate(categories)})
opacities = np.linspace(OPACITY_BOTTOM, OPACITY_TOP, len(categories)).tolist()

# Total revenue per month and its peak, found by rule over df
TOTAL = f"Total {REVENUE}"
totals = pd.DataFrame({MONTH: df[MONTH], TOTAL: df[SERIES].sum(axis=1)})
f_total = TOTAL.translate(ESCAPE)
peak = totals.loc[[totals[TOTAL].idxmax()]].assign(Label="Peak total")
y_top = float(totals[TOTAL].max()) * 1.12

# Stacked areas
area_chart = (
    alt.Chart(stack_df)
    .mark_area(line=alt.MarkConfig(strokeWidth=1.5))
    .encode(
        x=alt.X(
            f_month,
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
            f_revenue,
            type="quantitative",
            title=REVENUE,
            stack="zero",
            scale=alt.Scale(domain=[0, y_top], nice=False),
            axis=alt.Axis(
                labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK, gridColor=INK, gridOpacity=0.12
            ),
        ),
        color=alt.Color(
            f_category,
            type="nominal",
            title=[CATEGORY, "ordered by size"],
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
        opacity=alt.Opacity(
            f_category, type="nominal", scale=alt.Scale(domain=categories, range=opacities), legend=None
        ),
        order=alt.Order(RANK, type="quantitative", sort="ascending"),
        tooltip=[
            alt.Tooltip(f_month, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(f_category, type="nominal", title=CATEGORY),
            alt.Tooltip(f_revenue, type="quantitative", title=REVENUE, format=".1f"),
        ],
    )
)

# Dashed total-revenue trace on top of the stack
total_line = (
    alt.Chart(totals)
    .mark_line(color=INK, strokeDash=[6, 3], strokeWidth=2, opacity=0.5)
    .encode(
        x=alt.X(f_month, type="temporal", title=MONTH),
        y=alt.Y(f_total, type="quantitative", title=REVENUE),
        tooltip=[
            alt.Tooltip(f_month, type="temporal", title=MONTH, format="%B %Y"),
            alt.Tooltip(f_total, type="quantitative", title=TOTAL, format=".1f"),
        ],
    )
)

# Point and label on the month where the total peaks
peak_point = (
    alt.Chart(peak)
    .mark_point(shape="circle", size=60, filled=True, color=INK, opacity=0.9)
    .encode(x=alt.X(f_month, type="temporal"), y=alt.Y(f_total, type="quantitative"))
)
peak_text = (
    alt.Chart(peak)
    .mark_text(align="center", dy=-12, fontSize=10, fontWeight="bold", color=INK)
    .encode(x=alt.X(f_month, type="temporal"), y=alt.Y(f_total, type="quantitative"), text="Label:N")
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

# Save: PNG at 3200 x 1800, then centre on the exact canvas if it lands off (never crop)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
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
