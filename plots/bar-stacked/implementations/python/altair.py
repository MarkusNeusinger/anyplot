""" anyplot.ai
bar-stacked: Stacked Bar Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, first series is ALWAYS #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT = "Product Category"  # role: component
SALES = "Sales (Thousands USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        QUARTER: ["Q1"] * 4 + ["Q2"] * 4 + ["Q3"] * 4 + ["Q4"] * 4,
        PRODUCT: ["Electronics", "Clothing", "Home & Garden", "Sports"] * 4,
        SALES: [85, 62, 45, 38, 92, 71, 52, 44, 78, 65, 48, 41, 110, 88, 68, 55],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
STACK_ORDER = "Stack order"

# Components keep the data's order in every bar: first one at the bottom
plot_df = df.copy()
plot_df[STACK_ORDER] = pd.factorize(df[PRODUCT])[0]
totals = df.groupby(QUARTER, sort=False)[SALES].sum().reset_index()

bars = (
    alt.Chart(plot_df)
    .mark_bar(stroke=PAGE_BG, strokeWidth=1)
    .encode(
        x=alt.X(
            QUARTER.translate(ESCAPE),
            type="ordinal",
            title=QUARTER,
            sort=None,
            axis=alt.Axis(labelAngle=0, labelFontSize=12, titleFontSize=14),
        ),
        y=alt.Y(
            SALES.translate(ESCAPE),
            type="quantitative",
            aggregate="sum",
            title=SALES,
            axis=alt.Axis(labelFontSize=12, titleFontSize=14),
        ),
        color=alt.Color(
            PRODUCT.translate(ESCAPE),
            type="nominal",
            title=PRODUCT,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=12, labelFontSize=12, symbolSize=150, titlePadding=6, labelLimit=150, padding=8
            ),
        ),
        order=alt.Order(STACK_ORDER.translate(ESCAPE), type="quantitative", sort="ascending"),
        tooltip=[
            alt.Tooltip(QUARTER.translate(ESCAPE), type="ordinal", title=QUARTER),
            alt.Tooltip(PRODUCT.translate(ESCAPE), type="nominal", title=PRODUCT),
            alt.Tooltip(SALES.translate(ESCAPE), type="quantitative", title=SALES),
        ],
    )
)

# Total value labels above each stack
text = (
    alt.Chart(totals)
    .mark_text(fontSize=13, fontWeight="bold", dy=-8, color=INK)
    .encode(
        x=alt.X(QUARTER.translate(ESCAPE), type="ordinal", sort=None),
        y=alt.Y(SALES.translate(ESCAPE), type="quantitative"),
        text=alt.Text(SALES.translate(ESCAPE), type="quantitative", format=".0f"),
    )
)

chart = (
    (bars + text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("bar-stacked · python · altair · anyplot.ai", fontSize=20, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save as PNG and HTML with theme-suffixed filenames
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
