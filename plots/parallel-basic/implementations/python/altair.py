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
DIMENSIONS = [  # role: dimension_
    "Sepal Length (cm)",
    "Sepal Width (cm)",
    "Petal Length (cm)",
    "Petal Width (cm)",
    "Petal Area (cm2)",
    "Sepal Aspect Ratio",
]
OBSERVATION = "Observation"  # role: extra
AXIS = "Dimension"  # role: extra
SCALED = "Normalized value"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
n_per_species = 50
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
                DIMENSIONS[0]: sepal_length,
                DIMENSIONS[1]: sepal_width,
                DIMENSIONS[2]: petal_length,
                DIMENSIONS[3]: petal_width,
                DIMENSIONS[4]: petal_length * petal_width,
                DIMENSIONS[5]: sepal_length / sepal_width,
            }
        ).round(2)
    )
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(dict.fromkeys(df[SPECIES]))

# Bring every dimension to 0-1 so no variable's units squeeze the others flat
scaled = (df[DIMENSIONS] - df[DIMENSIONS].min()) / (df[DIMENSIONS].max() - df[DIMENSIONS].min())
scaled[OBSERVATION] = df.index
scaled[SPECIES] = df[SPECIES]
tooltip_values = df.copy()
tooltip_values[OBSERVATION] = df.index
long = scaled.melt(id_vars=[OBSERVATION, SPECIES], value_vars=DIMENSIONS, var_name=AXIS, value_name=SCALED).merge(
    tooltip_values, on=[OBSERVATION, SPECIES]
)

# Click a species in the legend to highlight it and dim the others
species_select = alt.selection_point(fields=[SPECIES], bind="legend", empty=True)

chart = (
    alt.Chart(long)
    .mark_line(strokeWidth=1.5)
    .encode(
        x=alt.X(
            AXIS.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=DIMENSIONS,
            axis=alt.Axis(labelAngle=-20, labelFontSize=11, labelPadding=6),
        ),
        y=alt.Y(
            SCALED.translate(ESCAPE),
            type="quantitative",
            title=SCALED,
            scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(labelFontSize=11, titleFontSize=13, tickCount=5),
        ),
        detail=alt.Detail(OBSERVATION.translate(ESCAPE), type="nominal"),
        color=alt.Color(
            SPECIES.translate(ESCAPE),
            type="nominal",
            title=SPECIES,
            sort=None,
            scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=13, labelFontSize=12, symbolSize=120, symbolStrokeWidth=3, orient="right", padding=8
            ),
        ),
        opacity=alt.condition(species_select, alt.value(0.4), alt.value(0.06)),
        tooltip=[alt.Tooltip(SPECIES.translate(ESCAPE), title=SPECIES)]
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
            fontSize=18,
            subtitleFontSize=12,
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

TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre on the target canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
