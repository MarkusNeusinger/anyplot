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

# Imprint palette: all eight positions in canonical order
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
SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH, PETAL_AREA, SEPAL_ASPECT = DIMENSIONS
np.random.seed(42)
n_per_species = 50
species_means = {"Setosa": (5.0, 3.4, 1.5, 0.2), "Versicolor": (5.9, 2.8, 4.3, 1.3), "Virginica": (6.6, 3.0, 5.5, 2.0)}
frames = []
for i, (name, (sl, sw, pl, pw)) in enumerate(species_means.items()):
    sepal_length = np.random.normal(sl, 0.35, n_per_species)
    sepal_width = np.random.normal(sw, 0.38, n_per_species)
    petal_length = np.random.normal(pl, 0.17 + i * 0.25, n_per_species)
    petal_width = np.random.normal(pw, 0.1 + i * 0.15, n_per_species)
    frames.append(
        pd.DataFrame(
            {
                SPECIES: name,
                SEPAL_LENGTH: sepal_length.round(2),
                SEPAL_WIDTH: sepal_width.round(2),
                PETAL_LENGTH: petal_length.round(2),
                PETAL_WIDTH: petal_width.round(2),
                PETAL_AREA: (petal_length * petal_width).round(2),
                SEPAL_ASPECT: (sepal_length / sepal_width).round(2),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
OBSERVATION, DIMENSION, NORMALIZED = "Observation", "Dimension", "Normalized Value"
species_names = list(df[SPECIES].unique())

# Min-max normalize every axis to 0-1; keep the original values for the tooltips
table = df.copy()
table[OBSERVATION] = table.index
table[DIMENSIONS] = (df[DIMENSIONS] - df[DIMENSIONS].min()) / (df[DIMENSIONS].max() - df[DIMENSIONS].min())
original = df[DIMENSIONS].add_suffix(" (original)")
long = table.melt(
    id_vars=[OBSERVATION, SPECIES], value_vars=DIMENSIONS, var_name=DIMENSION, value_name=NORMALIZED
).join(original, on=OBSERVATION)

# Click a species in the legend to highlight it and dim the others (HTML only)
species_select = alt.selection_point(fields=[SPECIES], bind="legend", empty=True)

spec = (
    alt.Chart(long)
    .mark_line(strokeWidth=2.0)
    .encode(
        x=alt.X(
            DIMENSION,
            type="nominal",
            sort=DIMENSIONS,
            title=None,
            axis=alt.Axis(labelAngle=-20, labelFontSize=14, labelPadding=10),
        ),
        y=alt.Y(
            NORMALIZED,
            type="quantitative",
            title=NORMALIZED,
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(labelFontSize=14, titleFontSize=17, tickCount=5),
        ),
        detail=alt.Detail(OBSERVATION, type="nominal"),
        color=alt.Color(
            SPECIES,
            type="nominal",
            title=SPECIES,
            sort=species_names,
            scale=alt.Scale(domain=species_names, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=17, labelFontSize=15, symbolSize=170, symbolStrokeWidth=3, padding=12, labelLimit=200
            ),
        ),
        opacity=alt.condition(species_select, alt.value(0.40), alt.value(0.06)),
        tooltip=[alt.Tooltip(SPECIES, type="nominal")]
        + [
            alt.Tooltip(f"{d} (original)".translate(ESCAPE), type="quantitative", title=d, format=".2f")
            for d in DIMENSIONS
        ],
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "parallel-basic · python · altair · anyplot.ai",
            subtitle="Setosa separates cleanly on petal traits, while Versicolor and Virginica overlap on sepal traits",
            fontSize=24,
            subtitleFontSize=14,
            subtitleColor=INK_SOFT,
            anchor="middle",
        ),
    )
    .add_params(species_select)
)

chart = (
    spec.configure_view(fill=PAGE_BG, strokeWidth=0)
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
