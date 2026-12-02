""" anyplot.ai
lollipop-basic: Basic Lollipop Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette position 1 — always the first series
BRAND = "#009E73"

CATEGORY = "Category"  # role: category
VALUE = "Sales (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Electronics",
            "Clothing",
            "Home & Garden",
            "Sports",
            "Books",
            "Toys",
            "Beauty",
            "Automotive",
            "Food & Grocery",
            "Pet Supplies",
        ],
        VALUE: [425000, 312000, 287000, 234000, 198000, 176000, 152000, 134000, 118000, 95000],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
df = df.sort_values(VALUE, ascending=False).reset_index(drop=True)

# Hover dims the other lollipops (interactive HTML only)
selection = alt.selection_point(fields=[CATEGORY], on="pointerover", empty=True)
opacity = alt.condition(selection, alt.value(1.0), alt.value(0.3))

x_enc = alt.X(
    CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY, sort=None, axis=alt.Axis(labelAngle=-45, labelPadding=8)
)
y_enc = alt.Y(
    VALUE.translate(ESCAPE),
    type="quantitative",
    title=VALUE,
    scale=alt.Scale(domain=[0, df[VALUE].max() * 1.05]),
    axis=alt.Axis(format="$,.0f"),
)

# Stems: thin rules from the zero baseline to the value
stems = (
    alt.Chart(df)
    .mark_rule(strokeWidth=3, color=BRAND)
    .encode(x=x_enc, y=y_enc, y2=alt.Y2(datum=0), opacity=opacity)
    .add_params(selection)
)

# Dots: circular markers at the values
dots = (
    alt.Chart(df)
    .mark_circle(size=520, color=BRAND, stroke=PAGE_BG, strokeWidth=2)
    .encode(
        x=x_enc,
        y=y_enc,
        opacity=opacity,
        tooltip=[
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE, format="$,.0f"),
        ],
    )
)

# Title: n=73 chars → fontsize = round(16 × 67/73) = 15
TITLE = "Product Sales by Category · lollipop-basic · python · altair · anyplot.ai"

chart = (
    alt.layer(stems, dots)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(TITLE, fontSize=15, anchor="start", color=INK, offset=10),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        domainOpacity=0,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        gridWidth=1,
        labelColor=INK_SOFT,
        labelFontSize=12,
        titleColor=INK,
        titleFontSize=14,
        titlePadding=12,
    )
    .configure_axisX(grid=False)
    .configure_axisY(grid=True, labelPadding=8)
    .configure_title(color=INK, fontWeight="bold")
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit to the exact 3200×1800 canvas (library prompt "Canvas"); never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
