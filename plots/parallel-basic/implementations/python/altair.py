"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SPECIES = "Species"  # role: category
DIMENSIONS = [
    "Sepal Length (cm)",
    "Sepal Width (cm)",
    "Petal Length (cm)",
    "Petal Width (cm)",
    "Petal Area (cm2)",
    "Sepal Aspect Ratio",
]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
n_per_species = 50
rows = []
for i, species in enumerate(["Setosa", "Versicolor", "Virginica"]):
    sepal_length = np.random.normal([5.0, 5.9, 6.6][i], 0.35, n_per_species)
    sepal_width = np.random.normal([3.4, 2.8, 3.0][i], 0.38, n_per_species)
    petal_length = np.random.normal([1.5, 4.3, 5.5][i], 0.17 + i * 0.25, n_per_species)
    petal_width = np.random.normal([0.2, 1.3, 2.0][i], 0.1 + i * 0.15, n_per_species)
    values = [
        sepal_length,
        sepal_width,
        petal_length,
        petal_width,
        petal_length * petal_width,
        sepal_length / sepal_width,
    ]
    rows.append(pd.DataFrame({SPECIES: species, **dict(zip(DIMENSIONS, values, strict=True))}))
df = pd.concat(rows, ignore_index=True).round(2)

# Plot: reads only df and the constants above
OBSERVATION = "Observation"
DIMENSION = "Dimension"
NORMALIZED = "Normalized Value"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Min-max normalise every axis to 0-1 so no variable's units squeeze the others
scaled = (df[DIMENSIONS] - df[DIMENSIONS].min()) / (df[DIMENSIONS].max() - df[DIMENSIONS].min())
long = (
    pd.concat([df[[SPECIES]], scaled], axis=1)
    .rename_axis(OBSERVATION)
    .reset_index()
    .melt(id_vars=[OBSERVATION, SPECIES], value_vars=DIMENSIONS, var_name=DIMENSION, value_name=NORMALIZED)
)
# Original values stay on every row for the tooltip
long = long.merge(df.rename_axis(OBSERVATION).reset_index(), on=[OBSERVATION, SPECIES])
species_order = list(df[SPECIES].dropna().unique())

# Click a species in the legend to highlight it and dim the others
species_select = alt.selection_point(fields=[SPECIES], bind="legend", empty=True)

chart = (
    alt.Chart(long)
    .mark_line(strokeWidth=2.0)
    .encode(
        x=alt.X(
            DIMENSION.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=DIMENSIONS,
            axis=alt.Axis(labelAngle=-20, labelFontSize=14, labelPadding=10),
        ),
        y=alt.Y(
            NORMALIZED.translate(ESCAPE),
            type="quantitative",
            title=NORMALIZED,
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(labelFontSize=14, titleFontSize=17, tickCount=5),
        ),
        detail=alt.Detail(OBSERVATION.translate(ESCAPE), type="nominal"),
        color=alt.Color(
            SPECIES.translate(ESCAPE),
            type="nominal",
            title=SPECIES,
            sort=species_order,
            scale=alt.Scale(domain=species_order, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=17,
                labelFontSize=15,
                symbolSize=170,
                symbolStrokeWidth=3,
                orient="right",
                padding=12,
                labelLimit=200,
            ),
        ),
        opacity=alt.condition(species_select, alt.value(0.40), alt.value(0.06)),
        tooltip=[alt.Tooltip(SPECIES.translate(ESCAPE), type="nominal", title=SPECIES)]
        + [alt.Tooltip(d.translate(ESCAPE), type="quantitative", title=d, format=".2f") for d in DIMENSIONS],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "parallel-basic · python · altair · anyplot.ai",
            subtitle="Setosa separates cleanly on petal traits, while Versicolor and Virginica overlap on sepal traits",
            fontSize=24,
            subtitleFontSize=15,
            subtitleColor=INK_SOFT,
            anchor="middle",
        ),
    )
    .add_params(species_select)
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        strokeWidth=0.5,
        cornerRadius=4,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
