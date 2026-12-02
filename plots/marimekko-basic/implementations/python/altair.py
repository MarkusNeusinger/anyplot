"""anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os
import sys


# The file is named altair.py; remove its own directory from sys.path so
# `import altair` resolves to the library, not this script.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _HERE]

import altair as alt
import pandas as pd
from PIL import Image


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per y category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
PRODUCT = "Product line"  # role: y_category
REVENUE = "Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        REGION: ["North America"] * 4 + ["Europe"] * 4 + ["Asia Pacific"] * 4 + ["Latin America"] * 4,
        PRODUCT: ["Electronics", "Clothing", "Food", "Home"] * 4,
        REVENUE: [120, 80, 60, 40, 90, 70, 50, 30, 100, 60, 80, 60, 40, 30, 35, 25],
    }
)


# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
F_REGION, F_PRODUCT, F_REVENUE = (c.translate(ESCAPE) for c in (REGION, PRODUCT, REVENUE))


def label_ink(hex_color):
    """White on dark fills, ink on light fills (relative luminance of the segment color)."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return "#FFFFFF" if 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.45 else "#1A1A17"


products = list(df[PRODUCT].drop_duplicates())
fills = {p: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, p in enumerate(products)}

# Bar widths: region totals as a share of the grand total, widest first
totals = df.groupby(REGION)[REVENUE].sum().sort_values(ascending=False, kind="stable").rename("total").reset_index()
totals["x_end"] = totals["total"].cumsum() / totals["total"].sum() * 100
totals["x_start"] = totals["x_end"] - totals["total"] / totals["total"].sum() * 100
totals["x_mid"] = (totals["x_start"] + totals["x_end"]) / 2
totals["label"] = totals[REGION] + "\n($" + totals["total"].round().astype(int).astype(str) + "M)"

# Segment heights: each product's share within its region, stacked in data order
cells = df.merge(totals, on=REGION)
cells["share"] = cells[REVENUE] / cells["total"] * 100
cells["rank"] = cells[PRODUCT].map({p: i for i, p in enumerate(products)})
cells = cells.sort_values([REGION, "rank"])
cells["y_end"] = cells.groupby(REGION)["share"].cumsum()
cells["y_start"] = cells["y_end"] - cells["share"]
cells["y_mid"] = (cells["y_start"] + cells["y_end"]) / 2
cells["text"] = cells[REVENUE].map(lambda v: "" if pd.isna(v) else f"${v:.0f}M")
cells["text_color"] = cells[PRODUCT].map(lambda p: label_ink(fills[p]))

# Legend-bound selection: clicking a legend swatch isolates that product line
highlight = alt.selection_point(fields=[PRODUCT], bind="legend")
opacity = alt.condition(highlight, alt.value(1.0), alt.value(0.3))
x_scale = alt.Scale(domain=[0, 100])
y_scale = alt.Scale(domain=[0, 100])

segments = (
    alt.Chart(cells)
    .mark_rect(stroke=PAGE_BG, strokeWidth=2, cornerRadius=2)
    .encode(
        x=alt.X("x_start", type="quantitative", axis=None, scale=x_scale),
        x2="x_end",
        y=alt.Y(
            "y_start",
            type="quantitative",
            scale=y_scale,
            axis=alt.Axis(title="Share of region revenue (%)", labelFontSize=11, titleFontSize=13),
        ),
        y2="y_end",
        color=alt.Color(
            F_PRODUCT,
            type="nominal",
            title=PRODUCT,
            sort=None,
            scale=alt.Scale(domain=products, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=13, labelFontSize=11, symbolSize=130, symbolType="circle", cornerRadius=6, padding=8
            ),
        ),
        opacity=opacity,
        tooltip=[
            alt.Tooltip(F_REGION, type="nominal", title=REGION),
            alt.Tooltip(F_PRODUCT, type="nominal", title=PRODUCT),
            alt.Tooltip(F_REVENUE, type="quantitative", title=REVENUE, format=",.0f"),
            alt.Tooltip("share", type="quantitative", title="% of region", format=".1f"),
        ],
    )
    .add_params(highlight)
)

value_labels = (
    alt.Chart(cells)
    .mark_text(align="center", baseline="middle", fontSize=11, fontWeight="bold")
    .encode(
        x=alt.X("x_mid", type="quantitative", scale=x_scale),
        y=alt.Y("y_mid", type="quantitative", scale=y_scale),
        text="text",
        color=alt.Color("text_color", type="nominal", scale=None, legend=None),
        opacity=opacity,
    )
)

# Region name and total under each variable-width bar, anchored at the bottom edge of the plot
region_labels = (
    alt.Chart(totals)
    .mark_text(
        align="center", baseline="top", dy=10, lineHeight=15, lineBreak="\n", fontSize=12, fontWeight="bold", color=INK
    )
    .encode(
        x=alt.X("x_mid", type="quantitative", scale=x_scale),
        y=alt.Y(datum=0, type="quantitative", scale=y_scale),
        text="label",
    )
)

chart = (
    alt.layer(segments, value_labels, region_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 10, "right": 10, "top": 10, "bottom": 30},
        background=PAGE_BG,
        title=alt.Title("marimekko-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad-only to the canonical target; never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
