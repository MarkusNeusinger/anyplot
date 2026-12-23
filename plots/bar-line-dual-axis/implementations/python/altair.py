""" anyplot.ai
bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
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

# Imprint palette: position 1 for the columns, position 2 for the line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: period
WIND_GENERATION = "Wind generation (GWh)"  # role: bar_value
CARBON_INTENSITY = "Grid carbon intensity (g CO₂/kWh)"  # role: line_value

# Data: replace this block with your own table, for example df = pd.read_csv("grid_monthly.csv")
df = pd.DataFrame(
    {
        MONTH: [
            "Jan 2025",
            "Feb 2025",
            "Mar 2025",
            "Apr 2025",
            "May 2025",
            "Jun 2025",
            "Jul 2025",
            "Aug 2025",
            "Sep 2025",
            "Oct 2025",
            "Nov 2025",
            "Dec 2025",
        ],
        WIND_GENERATION: [1480, 1395, 1260, 980, 760, 610, 575, 640, 890, 1170, 1390, 1525],
        CARBON_INTENSITY: [212.4, 224.8, 241.5, 268.2, 286.9, 301.7, 309.3, 297.6, 274.1, 249.8, 229.3, 205.6],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
BAR_COLOR = IMPRINT_PALETTE[0]
LINE_COLOR = IMPRINT_PALETTE[1]

line_lo = df[CARBON_INTENSITY].min()
line_hi = df[CARBON_INTENSITY].max()
line_pad = (line_hi - line_lo) * 0.15

x_period = alt.X(
    MONTH.translate(ESCAPE),
    type="ordinal",
    title=MONTH,
    sort=None,
    axis=alt.Axis(labelAngle=0, labelFontSize=10, titleFontSize=12, ticks=False),
)

tooltip = [
    alt.Tooltip(MONTH.translate(ESCAPE), title=MONTH),
    alt.Tooltip(WIND_GENERATION.translate(ESCAPE), title=WIND_GENERATION, format=",.0f"),
    alt.Tooltip(CARBON_INTENSITY.translate(ESCAPE), title=CARBON_INTENSITY, format=".1f"),
]

bars = (
    alt.Chart(df)
    .mark_bar(color=BAR_COLOR, opacity=0.9, cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
    .encode(
        x=x_period,
        y=alt.Y(
            WIND_GENERATION.translate(ESCAPE),
            type="quantitative",
            title=WIND_GENERATION,
            scale=alt.Scale(domain=[0, df[WIND_GENERATION].max() * 1.1], nice=False),
            axis=alt.Axis(
                orient="left",
                grid=True,
                titleColor=BAR_COLOR,
                labelColor=INK_SOFT,
                format=",.0f",
                tickCount=6,
                domain=False,
                ticks=False,
            ),
        ),
        tooltip=tooltip,
    )
)

line_base = alt.Chart(df).encode(
    x=x_period,
    y=alt.Y(
        CARBON_INTENSITY.translate(ESCAPE),
        type="quantitative",
        title=CARBON_INTENSITY,
        scale=alt.Scale(domain=[line_lo - line_pad, line_hi + line_pad], nice=False, zero=False),
        axis=alt.Axis(
            orient="right",
            grid=False,
            titleColor=LINE_COLOR,
            labelColor=INK_SOFT,
            tickCount=6,
            domain=False,
            ticks=False,
        ),
    ),
    tooltip=tooltip,
)
line = line_base.mark_line(color=LINE_COLOR, strokeWidth=4)
points = line_base.mark_point(filled=True, size=220, color=LINE_COLOR, stroke=PAGE_BG, strokeWidth=2, opacity=1)

chart = (
    alt.layer(bars, line + points)
    .resolve_scale(y="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "bar-line-dual-axis · python · altair · anyplot.ai",
            subtitle="Monthly wind output (columns, left) against the grid's average carbon intensity (line, right)",
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="bold",
        titlePadding=12,
    )
    .configure_title(color=INK)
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
