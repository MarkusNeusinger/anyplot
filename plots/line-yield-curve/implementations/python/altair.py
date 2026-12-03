""" anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: altair 6.3.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette; the red (position 5) is used semantically for the inverted curve
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor — inversion region shading

# Columns
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (Years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct
DATE = "Curve"  # role: date

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
# U.S. Treasury yield curves: normal (Jan 2022), inverted (Jul 2023), normalizing (Jan 2025)
labels = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "Jan 2022 (Normal)": [0.08, 0.21, 0.47, 0.78, 1.18, 1.42, 1.63, 1.78, 1.78, 2.11, 2.07],
    "Jul 2023 (Inverted)": [5.40, 5.49, 5.52, 5.40, 4.87, 4.56, 4.18, 4.06, 3.96, 4.22, 4.03],
    "Jan 2025 (Normalizing)": [4.34, 4.35, 4.30, 4.16, 4.20, 4.25, 4.38, 4.49, 4.58, 4.87, 4.81],
}
df = pd.DataFrame(
    [
        {MATURITY: lab, MATURITY_YEARS: yr, YIELD: y, DATE: name}
        for name, ys in curves.items()
        for lab, yr, y in zip(labels, years, ys, strict=True)
    ]
)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD = MATURITY_YEARS.translate(ESCAPE)
Y_FIELD = YIELD.translate(ESCAPE)
DATE_FIELD = DATE.translate(ESCAPE)

dates = list(dict.fromkeys(df[DATE].dropna()))
# Semantic colours: green = normal, red = inverted, blue = normalizing
colors = [IMPRINT_PALETTE[0], IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]][: len(dates)]
colors += IMPRINT_PALETTE[len(colors) + 2 :][: max(0, len(dates) - len(colors))]

x_min, x_max = df[MATURITY_YEARS].min(), df[MATURITY_YEARS].max()
y_top = df[YIELD].max() * 1.07

# Maturity ticks: one per distinct maturity, labelled by its name via a lookup expression
ticks = df.dropna(subset=[MATURITY_YEARS, MATURITY]).drop_duplicates(MATURITY_YEARS).sort_values(MATURITY_YEARS)
tick_lookup = dict(zip(ticks[MATURITY_YEARS].round(6), ticks[MATURITY], strict=True))
label_expr = (
    "{" + ", ".join(f"'{round(k * 1000000)}': '{v}'" for k, v in tick_lookup.items()) + "}"
    "[toString(round(datum.value * 1000000))]"
)

# Inversion region: from the shortest maturity to the last maturity before the curve's overall low
# at which the most inverted curve still yields more than at that low
inverted = df[df[DATE] == df.loc[df[YIELD].idxmax(), DATE]].sort_values(MATURITY_YEARS)
benchmark_years = inverted.loc[inverted[YIELD].idxmin(), MATURITY_YEARS]
above = inverted[(inverted[MATURITY_YEARS] < benchmark_years) & (inverted[YIELD] > inverted[YIELD].min())]
inv_end = pd.concat([above[MATURITY_YEARS], pd.Series([x_min])]).max()
peak = inverted.loc[inverted[YIELD].idxmax()]

inversion_shade = (
    alt.Chart(pd.DataFrame({"x0": [x_min], "x1": [inv_end], "y0": [0], "y1": [y_top]}))
    .mark_rect(opacity=0.12, color=ANYPLOT_AMBER)
    .encode(x=alt.X("x0:Q"), x2="x1:Q", y=alt.Y("y0:Q"), y2="y1:Q")
)

inversion_label = (
    alt.Chart(pd.DataFrame({"x": [x_min * 1.12], "y": [y_top * 0.03], "text": ["Inversion region"]}))
    .mark_text(fontSize=12, align="left", baseline="bottom", fontStyle="italic", color=INK_SOFT, fontWeight="bold")
    .encode(x="x:Q", y="y:Q", text="text:N")
)

peak_annotation = (
    alt.Chart(pd.DataFrame({"x": [peak[MATURITY_YEARS]], "y": [peak[YIELD]], "text": [f"Peak: {peak[YIELD]:.2f}%"]}))
    .mark_text(fontSize=12, align="left", dx=10, dy=-10, color=IMPRINT_PALETTE[4], fontWeight="bold")
    .encode(x="x:Q", y="y:Q", text="text:N")
)

title_str = "U.S. Treasury Yield Curves · line-yield-curve · python · altair · anyplot.ai"
title_fontsize = max(11, round(16 * 67 / len(title_str)))

x_enc = alt.X(
    X_FIELD,
    type="quantitative",
    title=MATURITY_YEARS,
    scale=alt.Scale(type="log", domain=[x_min, x_max], nice=False),
    axis=alt.Axis(grid=False, values=ticks[MATURITY_YEARS].tolist(), labelExpr=label_expr),
)
y_enc = alt.Y(Y_FIELD, type="quantitative", title=YIELD, scale=alt.Scale(domain=[0, y_top], nice=False))
color_enc = alt.Color(
    DATE_FIELD,
    type="nominal",
    scale=alt.Scale(domain=dates, range=colors),
    sort=dates,
    legend=alt.Legend(
        title=None,
        labelFontSize=10,
        labelLimit=300,
        orient="bottom-right",
        symbolStrokeWidth=3,
        symbolSize=100,
        padding=8,
    ),
)
tooltip = [
    alt.Tooltip(MATURITY.translate(ESCAPE), type="nominal", title=MATURITY),
    alt.Tooltip(Y_FIELD, type="quantitative", title=YIELD),
    alt.Tooltip(DATE_FIELD, type="nominal", title=DATE),
]

line = (
    alt.Chart(df)
    .mark_line(strokeWidth=3)
    .encode(x=x_enc, y=y_enc, color=color_enc, order=alt.Order(X_FIELD, type="quantitative"), tooltip=tooltip)
)
points = (
    alt.Chart(df)
    .mark_point(size=100, filled=True)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        color=alt.Color(DATE_FIELD, type="nominal", scale=alt.Scale(domain=dates, range=colors), legend=None),
        tooltip=tooltip,
    )
)

chart = (
    (inversion_shade + line + points + inversion_label + peak_annotation)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=title_fontsize, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.interactive().save(f"plot-{THEME}.html")
