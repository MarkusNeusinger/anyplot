"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import importlib
import os
import sys


# This file is named 'altair.py'. Remove the script directory (and '') from sys.path
# before loading the altair library to prevent this file from being imported as altair.
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if p not in ("", _script_dir)]

alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")
Image = importlib.import_module("PIL.Image")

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

# Data: replace this block with your own table, for example df = pd.read_csv("flowers.csv")
np.random.seed(42)
n_per_species = 50
SEPAL_LENGTH, SEPAL_WIDTH, PETAL_LENGTH, PETAL_WIDTH, PETAL_AREA, SEPAL_ASPECT = DIMENSIONS
rows = []
for i, species in enumerate(["Setosa", "Versicolor", "Virginica"]):
    sepal_length = np.random.normal([5.0, 5.9, 6.6][i], 0.35, n_per_species)
    sepal_width = np.random.normal([3.4, 2.8, 3.0][i], 0.38, n_per_species)
    petal_length = np.random.normal([1.5, 4.3, 5.5][i], 0.17 + i * 0.25, n_per_species)
    petal_width = np.random.normal([0.2, 1.3, 2.0][i], 0.1 + i * 0.15, n_per_species)
    rows.append(
        pd.DataFrame(
            {
                SPECIES: species,
                SEPAL_LENGTH: sepal_length,
                SEPAL_WIDTH: sepal_width,
                PETAL_LENGTH: petal_length,
                PETAL_WIDTH: petal_width,
                PETAL_AREA: petal_length * petal_width,
                SEPAL_ASPECT: sepal_length / sepal_width,
            }
        )
    )
df = pd.concat(rows, ignore_index=True).round(2)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
OBSERVATION, DIMENSION, NORMALIZED = "Observation", "Dimension", "Normalized Value"
species_names = list(df[SPECIES].dropna().unique())

# Normalize every axis to 0-1 so no variable's units squeeze the others flat
spans = df[DIMENSIONS].max() - df[DIMENSIONS].min()
normalized = (df[DIMENSIONS] - df[DIMENSIONS].min()) / spans
normalized[SPECIES] = df[SPECIES]
normalized[OBSERVATION] = df.index

# Long format retaining original values for tooltips
df_long = normalized.melt(id_vars=[OBSERVATION, SPECIES], var_name=DIMENSION, value_name=NORMALIZED)
df_long = df_long.merge(df[DIMENSIONS], left_on=OBSERVATION, right_index=True)

# Interactive selection: click a species in the legend to highlight/dim
species_select = alt.selection_point(fields=[SPECIES], bind="legend", empty=True)

chart = (
    alt.Chart(df_long)
    .mark_line(strokeWidth=2.0)
    .encode(
        x=alt.X(
            DIMENSION.translate(ESCAPE),
            type="nominal",
            sort=DIMENSIONS,
            axis=alt.Axis(labelAngle=-20, labelFontSize=14, title=None, labelPadding=10),
        ),
        y=alt.Y(
            NORMALIZED.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(labelFontSize=14, titleFontSize=17, title=NORMALIZED, tickCount=5),
        ),
        detail=alt.Detail(OBSERVATION.translate(ESCAPE), type="nominal"),
        color=alt.Color(
            SPECIES.translate(ESCAPE),
            type="nominal",
            scale=alt.Scale(domain=species_names, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                title=SPECIES,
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

# Pad (never crop) to the canonical canvas if vl-convert lands off target
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
