"""anyplot.ai
line-multi: Multi-Line Comparison Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
MONTH = "Month"  # role: x
PRODUCTS = ["Electronics", "Furniture", "Clothing", "Books"]  # role: y
PRODUCT = "Product Line"  # role: extra
SALES = "Sales (thousands USD)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
np.random.seed(42)
base = np.linspace(100, 150, 24)
df = pd.DataFrame(
    {
        MONTH: pd.date_range(start="2023-01-01", periods=24, freq="ME"),
        PRODUCTS[0]: base + np.cumsum(np.random.randn(24) * 5) + 50,
        PRODUCTS[1]: base * 0.8 + np.cumsum(np.random.randn(24) * 4),
        PRODUCTS[2]: base * 1.1 + np.sin(np.linspace(0, 4 * np.pi, 24)) * 20 + np.random.randn(24) * 3,
        PRODUCTS[3]: base * 0.6 + np.cumsum(np.random.randn(24) * 3) - 20,
    }
)

# Plot: reads only df and the constants above
long = df.melt(id_vars=MONTH, value_vars=PRODUCTS, var_name=PRODUCT, value_name=SALES)
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
month_f, sales_f, product_f = MONTH.translate(ESCAPE), SALES.translate(ESCAPE), PRODUCT.translate(ESCAPE)
series = list(PRODUCTS)

# The hero series is the one that ends highest: bold stroke, full opacity, markers, end label
last_rows = long.sort_values(MONTH).groupby(PRODUCT, sort=False).tail(1)
hero_row = last_rows.loc[[last_rows[SALES].idxmax()]].copy()
hero = hero_row[PRODUCT].iloc[0]
is_hero = alt.datum[PRODUCT] == hero
hero_row["Label"] = hero_row[SALES].round(0).astype(int).astype(str) + "k"

# One tick at the first date of each month, so every month label sits under the points of its own month
x_scale = alt.Scale(type="utc")
month_starts = df[MONTH].groupby(df[MONTH].dt.to_period("M")).min()
tick_values = [int(t.value // 10**6) for t in month_starts] if len(month_starts) <= 36 else alt.Undefined
month_label = (
    "(utcFormat(datum.value, '%m') == '01' || datum.index == 0)"
    " ? [utcFormat(datum.value, '%b'), utcFormat(datum.value, '%Y')] : utcFormat(datum.value, '%b')"
)

x_axis = alt.Axis(
    grid=False,
    values=tick_values,
    labelExpr=month_label,
    labelOverlap=False,
    labelColor=INK_SOFT,
    titleColor=INK,
    domainColor=INK_SOFT,
    tickColor=INK_SOFT,
)

base_chart = alt.Chart(long).encode(
    x=alt.X(month_f, type="temporal", title=MONTH, scale=x_scale, axis=x_axis),
    y=alt.Y(
        sales_f,
        type="quantitative",
        title=SALES,
        scale=alt.Scale(zero=False),
        axis=alt.Axis(
            labelColor=INK_SOFT,
            titleColor=INK,
            domainColor=INK_SOFT,
            tickColor=INK_SOFT,
            gridOpacity=0.15,
            gridColor=INK,
        ),
    ),
    color=alt.Color(
        product_f,
        type="nominal",
        title=PRODUCT,
        sort=None,
        scale=alt.Scale(domain=series, range=IMPRINT_PALETTE),
        legend=alt.Legend(
            titleColor=INK,
            labelColor=INK_SOFT,
            orient="right",
            symbolType="stroke",
            symbolStrokeWidth=3,
            symbolSize=140,
            fillColor=ELEVATED_BG,
            strokeColor=INK_SOFT,
            padding=8,
        ),
    ),
    strokeWidth=alt.condition(is_hero, alt.value(3.4), alt.value(1.8)),
    opacity=alt.condition(is_hero, alt.value(1.0), alt.value(0.9)),
    tooltip=[
        alt.Tooltip(month_f, type="temporal", title=MONTH, timeUnit="utcyearmonthdate"),
        alt.Tooltip(sales_f, type="quantitative", title=SALES, format=".2f"),
        alt.Tooltip(product_f, type="nominal", title=PRODUCT),
    ],
)

lines = base_chart.mark_line()
hero_points = base_chart.transform_filter(is_hero).mark_point(size=50, filled=True)
hero_label = (
    alt.Chart(hero_row)
    .mark_text(align="center", dy=-16, fontSize=11, fontWeight="bold", color=IMPRINT_PALETTE[series.index(hero)])
    .encode(
        x=alt.X(month_f, type="temporal", scale=x_scale, axis=x_axis),
        y=alt.Y(sales_f, type="quantitative", scale=alt.Scale(zero=False)),
        text=alt.Text("Label", type="nominal"),
    )
)

chart = (
    (lines + hero_points + hero_label)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(text="line-multi · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(labelFontSize=10, titleFontSize=12)
    .configure_legend(labelFontSize=10, titleFontSize=10)
)

# Save: hard target 3200x1800 (landscape)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.interactive().save(f"plot-{THEME}.html")
