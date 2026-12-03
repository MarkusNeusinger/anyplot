"""anyplot.ai
subplot-grid: Subplot Grid Layout
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
UNITS = "Units per order"  # role: x
ORDER_VALUE = "Order value ($)"  # role: y
MONTH = "Month"  # role: extra
REGION = "Region"  # role: extra
TARGET = "Monthly sales target ($K)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("orders.csv")
np.random.seed(42)
n_orders = 200
region_names = ["North", "South", "East", "West", "Central"]
month_starts = pd.date_range("2024-01-01", periods=12, freq="MS")
month_weights = np.linspace(1.0, 1.8, len(month_starts))
units = np.random.randint(1, 40, n_orders)
df = pd.DataFrame(
    {
        MONTH: np.random.choice(month_starts, n_orders, p=month_weights / month_weights.sum()),
        REGION: np.random.choice(region_names, n_orders),
        UNITS: units,
        ORDER_VALUE: units * np.random.uniform(8, 25, n_orders),
    }
)
monthly_sales = df.groupby(MONTH)[ORDER_VALUE].sum() / 1000
df[TARGET] = df[MONTH].map(
    pd.Series(np.linspace(0.85, 1.2, len(monthly_sales)) * monthly_sales.mean(), monthly_sales.index)
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SALES_LABEL = "Sales"
TARGET_LABEL = "Target"
REVENUE = "Revenue ($K)"
MONTHLY_SALES = "Monthly sales ($K)"
METRIC = "Metric"
ORDERS = "Orders"

monthly = pd.DataFrame(
    {SALES_LABEL: df.groupby(MONTH)[ORDER_VALUE].sum() / 1000, TARGET_LABEL: df.groupby(MONTH)[TARGET].first()}
).reset_index()
monthly = monthly.melt(id_vars=MONTH, var_name=METRIC, value_name=MONTHLY_SALES)
regional = (df.groupby(REGION, sort=False)[ORDER_VALUE].sum() / 1000).rename(REVENUE).reset_index()

VIEW_W, VIEW_H = 308, 133
AXIS_WIDTH = 52


def panel_title(text):
    return alt.Title(text, fontSize=13, anchor="start", color=INK, offset=6)


scatter = (
    alt.Chart(df)
    .mark_circle(size=40, opacity=0.7, color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(UNITS.translate(ESCAPE), type="quantitative", title=UNITS),
        y=alt.Y(ORDER_VALUE.translate(ESCAPE), type="quantitative", title=ORDER_VALUE),
        tooltip=[
            alt.Tooltip(UNITS.translate(ESCAPE), title=UNITS),
            alt.Tooltip(ORDER_VALUE.translate(ESCAPE), title=ORDER_VALUE, format=".0f"),
        ],
    )
    .properties(width=VIEW_W, height=VIEW_H, title=panel_title("Order value grows with units"))
)

line = (
    alt.Chart(monthly)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=alt.X(MONTH.translate(ESCAPE), type="temporal", title=MONTH, axis=alt.Axis(format="%b", tickCount=6)),
        y=alt.Y(MONTHLY_SALES.translate(ESCAPE), type="quantitative", title=MONTHLY_SALES, scale=alt.Scale(zero=False)),
        color=alt.Color(
            METRIC,
            type="nominal",
            title=None,
            sort=None,
            scale=alt.Scale(domain=[SALES_LABEL, TARGET_LABEL], range=IMPRINT_PALETTE),
            legend=alt.Legend(
                orient="none", legendX=398, legendY=6, labelFontSize=10, padding=3, symbolStrokeWidth=2.5
            ),
        ),
        strokeDash=alt.StrokeDash(
            METRIC,
            type="nominal",
            sort=None,
            scale=alt.Scale(domain=[SALES_LABEL, TARGET_LABEL], range=[[1, 0], [5, 4]]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip(MONTH.translate(ESCAPE), type="temporal", title=MONTH, format="%b %Y"),
            alt.Tooltip(METRIC, title=METRIC),
            alt.Tooltip(MONTHLY_SALES.translate(ESCAPE), title=MONTHLY_SALES, format=".2f"),
        ],
    )
    .properties(width=VIEW_W, height=VIEW_H, title=panel_title("Monthly sales against target"))
)

bar = (
    alt.Chart(regional)
    .mark_bar(color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(REGION, type="nominal", title=REGION, sort=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(REVENUE.translate(ESCAPE), type="quantitative", title=REVENUE),
        tooltip=[
            alt.Tooltip(REGION, title=REGION),
            alt.Tooltip(REVENUE.translate(ESCAPE), title=REVENUE, format=".1f"),
        ],
    )
    .properties(width=VIEW_W, height=VIEW_H, title=panel_title("Revenue by region"))
)

histogram = (
    alt.Chart(df)
    .mark_bar(color=IMPRINT_PALETTE[0], opacity=0.85, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(ORDER_VALUE.translate(ESCAPE), type="quantitative", title=ORDER_VALUE, bin=alt.Bin(maxbins=20)),
        y=alt.Y("count()", type="quantitative", title=ORDERS),
        tooltip=[alt.Tooltip("count()", type="quantitative", title=ORDERS)],
    )
    .properties(width=VIEW_W, height=VIEW_H, title=panel_title("Order value distribution"))
)

chart = (
    alt.vconcat(alt.hconcat(scatter, line, spacing=14), alt.hconcat(bar, histogram, spacing=14), spacing=14)
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title(
            "subplot-grid · python · altair · anyplot.ai", fontSize=16, anchor="middle", offset=8, color=INK
        ),
    )
    .configure_axis(
        labelFontSize=10,
        titleFontSize=11,
        gridOpacity=0.12,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_axisY(minExtent=AXIS_WIDTH, maxExtent=AXIS_WIDTH)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save outputs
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
