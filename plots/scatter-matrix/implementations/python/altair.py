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

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VARIABLES = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: variable_
SPECIES = "Species"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
n_per_species = 50
species_params = {
    "Setosa": [(5.0, 0.35), (3.4, 0.38), (1.5, 0.17), (0.25, 0.1)],
    "Versicolor": [(5.9, 0.52), (2.8, 0.31), (4.3, 0.47), (1.3, 0.2)],
    "Virginica": [(6.6, 0.64), (3.0, 0.32), (5.5, 0.55), (2.0, 0.27)],
}
rows = []
for species, params in species_params.items():
    for _ in range(n_per_species):
        row = {name: np.random.normal(mu, sd) for name, (mu, sd) in zip(VARIABLES, params, strict=True)}
        row[SPECIES] = species
        rows.append(row)
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(dict.fromkeys(df[SPECIES]))
color_scale = alt.Scale(domain=groups, range=IMPRINT_PALETTE)
color = alt.Color(SPECIES.translate(ESCAPE), type="nominal", title=SPECIES, scale=color_scale, sort=None)

# One shared domain per variable so cells in a column (and a row) line up
domains = {}
for var in VARIABLES:
    lo, hi = df[var].min(), df[var].max()
    pad = (hi - lo) * 0.05
    domains[var] = [float(lo - pad), float(hi + pad)]
ticks = {var: [round(float(d[0] + f * (d[1] - d[0])), 1) for f in (0.12, 0.5, 0.88)] for var, d in domains.items()}

TICKS = 14  # tick label size, in chart units (saved at 2x)
TITLES = 18  # axis title size
CELL_W, CELL_H = 224, 238
last = len(VARIABLES) - 1

charts = []
for i, row_var in enumerate(VARIABLES):
    row_charts = []
    for j, col_var in enumerate(VARIABLES):
        x_axis = alt.Axis(
            title=col_var if i == last else None,
            labels=i == last,
            ticks=i == last,
            values=ticks[col_var],
            format=".1f",
            labelFontSize=TICKS,
            titleFontSize=TITLES,
            titlePadding=8,
            grid=True,
        )
        x_scale = alt.Scale(domain=domains[col_var], nice=False, zero=False)
        if i == j:
            # Diagonal: stacked per-species histogram; the y axis is a count, so only its title (the variable) shows
            cell = (
                alt.Chart(df)
                .mark_bar(opacity=0.8, clip=True)
                .encode(
                    alt.X(
                        col_var.translate(ESCAPE),
                        type="quantitative",
                        bin=alt.Bin(maxbins=14, extent=domains[col_var]),
                        scale=x_scale,
                        axis=x_axis,
                    ),
                    alt.Y(
                        "count()",
                        type="quantitative",
                        axis=alt.Axis(
                            title=row_var if j == 0 else None,
                            labels=False,
                            ticks=False,
                            grid=False,
                            titleFontSize=TITLES,
                            titlePadding=8,
                        ),
                    ),
                    color,
                )
            )
        else:
            cell = (
                alt.Chart(df)
                .mark_circle(size=34, opacity=0.6)
                .encode(
                    alt.X(col_var.translate(ESCAPE), type="quantitative", scale=x_scale, axis=x_axis),
                    alt.Y(
                        row_var.translate(ESCAPE),
                        type="quantitative",
                        scale=alt.Scale(domain=domains[row_var], nice=False, zero=False),
                        axis=alt.Axis(
                            title=row_var if j == 0 else None,
                            labels=j == 0,
                            ticks=j == 0,
                            values=ticks[row_var],
                            format=".1f",
                            labelFontSize=TICKS,
                            titleFontSize=TITLES,
                            titlePadding=8,
                            grid=True,
                        ),
                    ),
                    color,
                    tooltip=[
                        alt.Tooltip(SPECIES.translate(ESCAPE), type="nominal", title=SPECIES),
                        alt.Tooltip(col_var.translate(ESCAPE), type="quantitative", title=col_var, format=".2f"),
                        alt.Tooltip(row_var.translate(ESCAPE), type="quantitative", title=row_var, format=".2f"),
                    ],
                )
            )
        row_charts.append(cell.properties(width=CELL_W, height=CELL_H))
    charts.append(alt.hconcat(*row_charts, spacing=6))

chart = (
    alt.vconcat(*charts, spacing=6)
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title(text="scatter-matrix · python · altair · anyplot.ai", fontSize=26, anchor="middle", offset=12),
    )
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=1)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=20,
        labelFontSize=18,
        symbolSize=300,
        symbolOpacity=0.85,
        padding=10,
        orient="right",
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=2.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre on the target canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
