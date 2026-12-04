"""anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
"""

import os
import sys


# Handle module shadowing by removing current directory from path
sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CELL = 126  # edge of one grid cell in px before scale_factor

# Columns
VARIABLES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: variable_
SPECIES = "Species"  # role: group

# Data - Iris-like measurements: 4 variables, 3 species, 50 flowers each
np.random.seed(42)
profiles = {
    "Setosa": [(5.0, 0.35), (3.4, 0.38), (1.5, 0.17), (0.25, 0.1)],
    "Versicolor": [(5.9, 0.52), (2.8, 0.31), (4.3, 0.47), (1.3, 0.2)],
    "Virginica": [(6.6, 0.64), (3.0, 0.32), (5.5, 0.55), (2.0, 0.27)],
}
rows = []
for species, params in profiles.items():
    for _ in range(50):
        rows.append([np.random.normal(mean, sd) for mean, sd in params] + [species])
df = pd.DataFrame(rows, columns=[*VARIABLES, SPECIES])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
variables = VARIABLES
species_order = list(df[SPECIES].unique())
color_scale = alt.Scale(domain=species_order, range=IMPRINT_PALETTE[: len(species_order)])


def axis(show, title, orient):
    """Tick labels and title on the grid's outer edge only; sparse ticks keep neighbours apart."""
    if not show:
        return alt.Axis(labels=False, ticks=False, title=None, domain=False, grid=True)
    return alt.Axis(orient=orient, title=title, tickCount=3, labelFontSize=9, titleFontSize=11, labelPadding=3)


rows_of_charts = []
for i, row_var in enumerate(variables):
    row = []
    for j, col_var in enumerate(variables):
        # One shared range per variable: columns share x, rows share y, histogram bars stay inside the cell
        col_pad = (df[col_var].max() - df[col_var].min()) * 0.05
        x_domain = [df[col_var].min() - col_pad, df[col_var].max() + col_pad]
        x_scale = alt.Scale(domain=x_domain, nice=False, zero=False)
        x_axis = axis(i == len(variables) - 1, col_var, "bottom")
        # The same legend on every cell: Vega-Lite merges them into one for the whole grid
        legend = alt.Legend(
            title=SPECIES, titleFontSize=11, labelFontSize=10, symbolSize=120, orient="right", padding=8
        )
        color = alt.Color(SPECIES, type="nominal", title=SPECIES, scale=color_scale, legend=legend)
        if i == j:
            cell = (
                alt.Chart(df)
                .mark_bar(opacity=0.85, stroke=PAGE_BG, strokeWidth=0.4, clip=True)
                .encode(
                    x=alt.X(
                        col_var.translate(ESCAPE),
                        type="quantitative",
                        bin=alt.Bin(maxbins=10, extent=x_domain),
                        scale=x_scale,
                        axis=x_axis,
                    ),
                    y=alt.Y("count()", type="quantitative", axis=axis(False, None, "left")),
                    color=color,
                )
            )
        else:
            y_domain = [df[row_var].min() - (df[row_var].max() - df[row_var].min()) * 0.05] + [
                df[row_var].max() + (df[row_var].max() - df[row_var].min()) * 0.05
            ]
            # Row values go on the left edge; the first row has a diagonal histogram there, so it uses the right edge
            y_axis = (
                axis(j == 0 and i > 0, row_var, "left")
                if not (i == 0 and j == len(variables) - 1)
                else axis(True, row_var, "right")
            )
            cell = (
                alt.Chart(df)
                .mark_circle(size=16, opacity=0.6)
                .encode(
                    x=alt.X(col_var.translate(ESCAPE), type="quantitative", scale=x_scale, axis=x_axis),
                    y=alt.Y(
                        row_var.translate(ESCAPE),
                        type="quantitative",
                        scale=alt.Scale(domain=y_domain, nice=False, zero=False),
                        axis=y_axis,
                    ),
                    color=color,
                    tooltip=[
                        alt.Tooltip(SPECIES, type="nominal"),
                        alt.Tooltip(col_var.translate(ESCAPE), type="quantitative", title=col_var, format=".2f"),
                        alt.Tooltip(row_var.translate(ESCAPE), type="quantitative", title=row_var, format=".2f"),
                    ],
                )
            )
        row.append(cell.properties(width=CELL, height=CELL))
    rows_of_charts.append(alt.hconcat(*row, spacing=6))

chart = (
    alt.vconcat(*rows_of_charts, spacing=6)
    .properties(
        title=alt.Title(text="scatter-matrix · python · altair · anyplot.ai", fontSize=15, anchor="middle", offset=8),
        background=PAGE_BG,
        padding=10,
    )
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=0.5)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Compound chart: scale an overshoot down as a whole (never crop), then centre it on PAGE_BG
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
