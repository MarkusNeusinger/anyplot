"""anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SEPAL_LENGTH = "Sepal length (cm)"  # role: variables
SEPAL_WIDTH = "Sepal width (cm)"  # role: extra
PETAL_LENGTH = "Petal length (cm)"  # role: extra
PETAL_WIDTH = "Petal width (cm)"  # role: extra
SPECIES = "Species"  # role: extra
VARIABLES = [SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH]

# Data: replace this block with your own table, for example df = pd.read_csv("flowers.csv")
np.random.seed(42)
profiles = {
    "Setosa": [(5.0, 0.35), (3.4, 0.38), (1.5, 0.17), (0.25, 0.1)],
    "Versicolor": [(5.9, 0.52), (2.8, 0.31), (4.3, 0.47), (1.3, 0.2)],
    "Virginica": [(6.6, 0.64), (3.0, 0.32), (5.5, 0.55), (2.0, 0.27)],
}
rows = []
for species, params in profiles.items():
    for _ in range(50):
        row = {name: np.random.normal(mu, sd) for name, (mu, sd) in zip(VARIABLES, params, strict=True)}
        row[SPECIES] = species
        rows.append(row)
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(df[SPECIES].dropna().unique())
color_scale = alt.Scale(domain=groups, range=IMPRINT_PALETTE)
last = len(VARIABLES) - 1
CELL = 118

rows_of_cells = []
for i, row_var in enumerate(VARIABLES):
    cells = []
    for j, col_var in enumerate(VARIABLES):
        # Shared limits per variable: a column shares its x range, a row its y range
        x_lo, x_hi = df[col_var].min(), df[col_var].max()
        x_pad = 0.06 * (x_hi - x_lo)
        x_scale = alt.Scale(domain=[x_lo - x_pad, x_hi + x_pad], nice=False, zero=False)
        x_axis = alt.Axis(
            title=col_var if i == last else None, labels=i == last, ticks=i == last, tickCount=3, grid=False
        )
        # One identical legend on every cell: Vega-Lite merges them into a single grid legend
        legend = alt.Legend(title=SPECIES, symbolType="circle", symbolSize=160, symbolOpacity=1, orient="right")
        # Variable names run along the left edge; values only where a cell touches an edge
        if row_var == col_var:
            y_axis = alt.Axis(title=row_var, labels=False, ticks=False, grid=False) if j == 0 else None
            cell = (
                alt.Chart(df)
                .mark_bar(opacity=0.85)
                .encode(
                    x=alt.X(
                        col_var.translate(ESCAPE),
                        type="quantitative",
                        bin=alt.Bin(maxbins=14),
                        scale=x_scale,
                        axis=x_axis,
                    ),
                    y=alt.Y("count()", type="quantitative", title=None, axis=y_axis),
                    color=alt.Color(
                        SPECIES.translate(ESCAPE), type="nominal", title=SPECIES, scale=color_scale, legend=legend
                    ),
                )
            )
        else:
            y_lo, y_hi = df[row_var].min(), df[row_var].max()
            y_pad = 0.06 * (y_hi - y_lo)
            y_scale = alt.Scale(domain=[y_lo - y_pad, y_hi + y_pad], nice=False, zero=False)
            y_axis = alt.Axis(title=row_var if j == 0 else None, labels=j == 0, ticks=j == 0, tickCount=3, grid=False)
            cell = (
                alt.Chart(df)
                .mark_circle(size=16, opacity=0.6)
                .encode(
                    x=alt.X(col_var.translate(ESCAPE), type="quantitative", title=col_var, scale=x_scale, axis=x_axis),
                    y=alt.Y(row_var.translate(ESCAPE), type="quantitative", title=row_var, scale=y_scale, axis=y_axis),
                    color=alt.Color(
                        SPECIES.translate(ESCAPE), type="nominal", title=SPECIES, scale=color_scale, legend=legend
                    ),
                    tooltip=[
                        alt.Tooltip(SPECIES.translate(ESCAPE), type="nominal", title=SPECIES),
                        alt.Tooltip(col_var.translate(ESCAPE), type="quantitative", title=col_var, format=".2f"),
                        alt.Tooltip(row_var.translate(ESCAPE), type="quantitative", title=row_var, format=".2f"),
                    ],
                )
            )
        cells.append(cell.properties(width=CELL, height=CELL))
    rows_of_cells.append(alt.hconcat(*cells, spacing=6))

chart = (
    alt.vconcat(*rows_of_cells, spacing=6)
    .properties(
        title=alt.Title(text="scatter-matrix · python · altair · anyplot.ai", fontSize=18, anchor="middle", offset=10),
        background=PAGE_BG,
        padding=10,
    )
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=9,
        titleFontSize=11,
        labelOverlap=True,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        padding=6,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    # A compound chart ignores autosize: scale an overshoot down whole (never crop), centre on the page color
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
