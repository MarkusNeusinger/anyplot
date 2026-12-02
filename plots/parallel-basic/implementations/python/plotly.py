""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"


# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: dimension_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("flowers.csv")
np.random.seed(42)
n_per_species = 50
profiles = {
    "Setosa": [(5.0, 0.35), (3.4, 0.38), (1.5, 0.17), (0.25, 0.11)],
    "Versicolor": [(5.9, 0.52), (2.8, 0.31), (4.3, 0.47), (1.3, 0.20)],
    "Virginica": [(6.6, 0.64), (3.0, 0.32), (5.6, 0.55), (2.0, 0.27)],
}
frames = []
for species, params in profiles.items():
    frame = pd.DataFrame(
        {dim: np.random.normal(mean, sd, n_per_species) for dim, (mean, sd) in zip(DIMENSIONS, params, strict=True)}
    )
    frame[SPECIES] = species
    frames.append(frame)
df = pd.concat(frames, ignore_index=True)

# Plot
# Parcoords has no categorical legend: a stepped colorscale plus a colorbar with
# one tick per species stands in for it. Colors are plain hex, so hues match across themes.
species_names = list(df[SPECIES].unique())
codes = df[SPECIES].map({name: i for i, name in enumerate(species_names)})
n_species = len(species_names)
colorscale = []
for i in range(n_species):
    colorscale += [[i / n_species, IMPRINT_PALETTE[i]], [(i + 1) / n_species, IMPRINT_PALETTE[i]]]

fig = go.Figure(
    data=go.Parcoords(
        line={
            "color": codes,
            "colorscale": colorscale,
            "showscale": True,
            "cmin": -0.5,
            "cmax": n_species - 0.5,
            "colorbar": {
                "title": {"text": SPECIES, "font": {"size": 12, "color": INK}},
                "tickvals": list(range(n_species)),
                "ticktext": species_names,
                "tickfont": {"size": 10, "color": INK_SOFT},
                "len": 0.6,
                "y": 0.5,
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
            },
        },
        dimensions=[
            {"label": dim, "values": df[dim], "range": [float(np.floor(df[dim].min())), float(np.ceil(df[dim].max()))]}
            for dim in DIMENSIONS
        ],
        labelfont={"size": 12, "color": INK},
        tickfont={"size": 10, "color": INK_SOFT},
        # Range labels would repeat the end ticks, so they are drawn fully transparent
        rangefont={"size": 10, "color": "rgba(0,0,0,0)"},
    )
)

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "parallel-basic · python · plotly · anyplot.ai",
        "subtitle": {
            "text": "Setosa (green) clusters tightly at low petal dimensions"
            " — clearly separated from Versicolor and Virginica",
            "font": {"size": 12, "color": INK_SOFT},
        },
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 110, "t": 110, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
