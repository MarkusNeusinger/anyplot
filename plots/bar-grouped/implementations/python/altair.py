"""anyplot.ai
bar-grouped: Grouped Bar Chart
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
QUARTER = "Quarter"  # role: category
PRODUCT_LINE = "Product Line"  # role: group
REVENUE = "Revenue (thousands USD)"  # role: value

# Data: quarterly revenue by product line. Replace with your own table, for example
# df = pd.read_csv("revenue.csv")
quarters = ["Q1", "Q2", "Q3", "Q4"]
products = ["Software", "Hardware", "Services"]
revenue = {"Software": [120, 145, 132, 168], "Hardware": [85, 78, 92, 105], "Services": [45, 52, 68, 75]}
df = pd.DataFrame(
    {
        QUARTER: [q for q in quarters for _ in products],
        PRODUCT_LINE: [p for _ in quarters for p in products],
        REVENUE: [revenue[p][i] for i in range(len(quarters)) for p in products],
    }
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
q_field, p_field, r_field = (c.translate(ESCAPE) for c in (QUARTER, PRODUCT_LINE, REVENUE))

# Legend-bound selection: click a product in the legend to isolate it
product_selection = alt.selection_point(fields=[p_field], bind="legend")

bars = (
    alt.Chart(df)
    .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
    .encode(
        x=alt.X(
            q_field,
            type="ordinal",
            title=QUARTER,
            sort=None,
            axis=alt.Axis(labelAngle=0, labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK),
        ),
        xOffset=alt.XOffset(p_field, type="nominal", sort=None),
        y=alt.Y(
            r_field,
            type="quantitative",
            title=REVENUE,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelColor=INK_SOFT, titleColor=INK),
        ),
        color=alt.Color(
            p_field,
            type="nominal",
            title=PRODUCT_LINE,
            sort=None,
            scale=alt.Scale(range=IMPRINT_PALETTE),
            legend=alt.Legend(titleFontSize=10, labelFontSize=10, orient="bottom", direction="horizontal"),
        ),
        opacity=alt.condition(product_selection, alt.value(1.0), alt.value(0.25)),
        tooltip=[
            alt.Tooltip(q_field, title=QUARTER),
            alt.Tooltip(p_field, title=PRODUCT_LINE),
            alt.Tooltip(r_field, title=REVENUE),
        ],
    )
    .add_params(product_selection)
)

# Value labels above each bar
labels = (
    alt.Chart(df)
    .mark_text(dy=-6, fontSize=9, color=INK_SOFT)
    .encode(
        x=alt.X(q_field, type="ordinal", sort=None),
        xOffset=alt.XOffset(p_field, type="nominal", sort=None),
        y=alt.Y(r_field, type="quantitative"),
        text=alt.Text(r_field, type="quantitative", format=".0f"),
    )
)

# Callout on the tallest bar of the whole chart
peak = df.loc[[df[REVENUE].idxmax()]].assign(note="peak")
callout_text = (
    alt.Chart(peak)
    .mark_text(dy=-22, fontSize=9, fontWeight="bold", color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(q_field, type="ordinal", sort=None),
        xOffset=alt.XOffset(p_field, type="nominal", sort=None),
        y=alt.Y(r_field, type="quantitative"),
        text=alt.Text("note", type="nominal"),
    )
)

chart = (
    alt.layer(bars, labels, callout_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("bar-grouped · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10)
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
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
