""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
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
DISTRICT = "District"  # role: category
DIMENSIONS = [
    "Living area (m²)",
    "Rooms",
    "Rent (€/month)",
    "Heating (€/month)",
    "Building age (years)",
    "Distance to center (km)",
]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("flats.csv")
AREA, ROOMS, RENT, HEATING, AGE, DISTANCE = DIMENSIONS
rng = np.random.default_rng(42)
n_per_district = 30
# per district: (mean area m², area sd, rent €/m², mean age years, age sd, mean distance km, distance sd)
districts = {
    "Old town": (60, 12, 17.5, 95, 15, 2.0, 0.6),
    "Suburb": (85, 15, 12.5, 40, 12, 8.0, 2.0),
    "New district": (72, 13, 15.0, 10, 3, 5.0, 1.5),
}
frames = []
for name, (area_mean, area_sd, rent_rate, age_mean, age_sd, dist_mean, dist_sd) in districts.items():
    area = rng.normal(area_mean, area_sd, n_per_district)
    age = rng.normal(age_mean, age_sd, n_per_district)
    frames.append(
        pd.DataFrame(
            {
                DISTRICT: name,
                AREA: area.round(1),
                ROOMS: np.round((area / 24 + rng.normal(0, 0.35, n_per_district)) * 2) / 2,
                RENT: (rent_rate * area + rng.normal(0, 60, n_per_district)).round(0),
                HEATING: (40 + 0.3 * area + 0.6 * age + rng.normal(0, 10, n_per_district)).round(0),
                AGE: age.round(0),
                DISTANCE: rng.normal(dist_mean, dist_sd, n_per_district).round(1),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
OBSERVATION, DIMENSION, NORMALIZED = "Observation", "Dimension", "Normalized Value"
district_names = list(df[DISTRICT].unique())

# Min-max normalize every axis to 0-1; keep the original values for the tooltips
table = df.copy()
table[OBSERVATION] = table.index
table[DIMENSIONS] = (df[DIMENSIONS] - df[DIMENSIONS].min()) / (df[DIMENSIONS].max() - df[DIMENSIONS].min())
original = df[DIMENSIONS].add_suffix(" (original)")
long = table.melt(
    id_vars=[OBSERVATION, DISTRICT], value_vars=DIMENSIONS, var_name=DIMENSION, value_name=NORMALIZED
).join(original, on=OBSERVATION)

# Click a district in the legend to highlight it and dim the others (HTML only)
district_select = alt.selection_point(fields=[DISTRICT], bind="legend", empty=True)

spec = (
    alt.Chart(long)
    .mark_line(strokeWidth=2.0)
    .encode(
        x=alt.X(
            DIMENSION,
            type="nominal",
            sort=DIMENSIONS,
            title=None,
            axis=alt.Axis(
                labelAngle=-20,
                labelFontSize=14,
                labelPadding=10,
                grid=True,
                gridColor=INK_SOFT,
                gridOpacity=0.8,
                gridWidth=2,
            ),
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
            DISTRICT,
            type="nominal",
            title=DISTRICT,
            sort=district_names,
            scale=alt.Scale(domain=district_names, range=IMPRINT_PALETTE),
            legend=alt.Legend(
                titleFontSize=17, labelFontSize=15, symbolSize=170, symbolStrokeWidth=3, padding=12, labelLimit=200
            ),
        ),
        opacity=alt.condition(district_select, alt.value(0.40), alt.value(0.06)),
        tooltip=[alt.Tooltip(DISTRICT, type="nominal")]
        + [
            alt.Tooltip(f"{d} (original)".translate(ESCAPE), type="quantitative", title=d, format=",.1f")
            for d in DIMENSIONS
        ],
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("parallel-basic · python · altair · anyplot.ai", fontSize=24, anchor="middle"),
    )
    .add_params(district_select)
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
