"""anyplot.ai
bar-stacked-percent: 100% Stacked Bar Chart
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_MIN_SHARE = 0.10  # segments below this share of their bar are left unlabeled

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: category
SOURCE = "Energy Source"  # role: component
SHARE = "Share of Energy Mix (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("energy.csv")
df = pd.DataFrame(
    {
        COUNTRY: ["USA"] * 4 + ["China"] * 4 + ["Germany"] * 4 + ["Brazil"] * 4 + ["India"] * 4,
        SOURCE: ["Fossil Fuels", "Nuclear", "Renewables", "Hydro"] * 5,
        SHARE: [60, 18, 15, 7, 65, 5, 18, 12, 40, 12, 38, 10, 15, 3, 12, 70, 72, 3, 18, 7],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
sources = list(pd.unique(df[SOURCE]))

# Rank each component by first appearance so every bar stacks in the same order,
# bottom to top, matching the legend top to bottom.
plot_df = df.assign(Rank=df[SOURCE].map({s: i for i, s in enumerate(sources)}))
plot_df = plot_df.sort_values([COUNTRY, "Rank"], kind="stable")

# Segment midpoint (fraction of its bar) for centering labels, and the label text
bar_total = plot_df.groupby(COUNTRY, sort=False)[SHARE].transform("sum")
seg_end = plot_df.groupby(COUNTRY, sort=False)[SHARE].cumsum() / bar_total
plot_df["Mid"] = seg_end - plot_df[SHARE] / bar_total / 2
share = (plot_df[SHARE] / bar_total).astype(float)
text = (share * 100).round().astype("Int64").astype(str) + "%"
plot_df["Label"] = text.where(share >= LABEL_MIN_SHARE, "")

bars = (
    alt.Chart(plot_df)
    .mark_bar(stroke="white", strokeWidth=1)
    .encode(
        x=alt.X(
            COUNTRY.translate(ESCAPE),
            type="nominal",
            sort=None,
            title=COUNTRY,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, labelAngle=0),
        ),
        y=alt.Y(
            SHARE.translate(ESCAPE),
            type="quantitative",
            stack="normalize",
            title=SHARE,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, format="%"),
        ),
        color=alt.Color(
            SOURCE.translate(ESCAPE),
            type="nominal",
            title=SOURCE,
            scale=alt.Scale(domain=sources, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=10, labelFontSize=10, orient="right", symbolSize=80, symbolStrokeWidth=0, padding=8
            ),
        ),
        order=alt.Order("Rank:Q", sort="ascending"),
        tooltip=[
            alt.Tooltip(COUNTRY.translate(ESCAPE), type="nominal", title=COUNTRY),
            alt.Tooltip(SOURCE.translate(ESCAPE), type="nominal", title=SOURCE),
            alt.Tooltip(SHARE.translate(ESCAPE), type="quantitative", title=SHARE, format=".1f"),
        ],
    )
)

# Percentage labels centered within each segment via the precomputed midpoint
labels = (
    alt.Chart(plot_df)
    .mark_text(fontSize=11, fontWeight="bold", color="#FFFFFF")
    .encode(
        x=alt.X(COUNTRY.translate(ESCAPE), type="nominal", sort=None),
        y=alt.Y("Mid:Q", title=SHARE, scale=alt.Scale(domain=[0, 1])),
        text=alt.Text("Label:N"),
    )
)

chart = (
    alt.layer(bars, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("bar-stacked-percent · python · altair · anyplot.ai", fontSize=16, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas safety net: a chart that fits is untouched; never crop.
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
