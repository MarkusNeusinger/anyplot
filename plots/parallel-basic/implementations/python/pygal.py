"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the installed pygal package

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, first series is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SPECIES = "Species"  # role: category
DIMENSIONS = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
# Iris measurements, 15 flowers per species
df = pd.DataFrame(
    {
        SPECIES: ["Setosa"] * 15 + ["Versicolor"] * 15 + ["Virginica"] * 15,
        DIMENSIONS[0]: [
            5.1,
            4.9,
            4.7,
            4.6,
            5.0,
            5.4,
            4.6,
            5.0,
            4.4,
            4.9,
            5.4,
            4.8,
            4.8,
            4.3,
            5.8,
            7.0,
            6.4,
            6.9,
            5.5,
            6.5,
            5.7,
            6.3,
            4.9,
            6.6,
            5.2,
            5.0,
            5.9,
            6.0,
            6.1,
            5.6,
            6.3,
            5.8,
            7.1,
            6.3,
            6.5,
            7.6,
            4.9,
            7.3,
            6.7,
            7.2,
            6.5,
            6.4,
            6.8,
            5.7,
            5.8,
        ],
        DIMENSIONS[1]: [
            3.5,
            3.0,
            3.2,
            3.1,
            3.6,
            3.9,
            3.4,
            3.4,
            2.9,
            3.1,
            3.7,
            3.4,
            3.0,
            3.0,
            4.0,
            3.2,
            3.2,
            3.1,
            2.3,
            2.8,
            2.8,
            3.3,
            2.4,
            2.9,
            2.7,
            2.0,
            3.0,
            2.2,
            2.9,
            2.9,
            3.3,
            2.7,
            3.0,
            2.9,
            3.0,
            3.0,
            2.5,
            2.9,
            2.5,
            3.6,
            3.2,
            2.7,
            3.0,
            2.5,
            2.8,
        ],
        DIMENSIONS[2]: [
            1.4,
            1.4,
            1.3,
            1.5,
            1.4,
            1.7,
            1.4,
            1.5,
            1.4,
            1.5,
            1.5,
            1.6,
            1.4,
            1.1,
            1.2,
            4.7,
            4.5,
            4.9,
            4.0,
            4.6,
            4.5,
            4.7,
            3.3,
            4.6,
            3.9,
            3.5,
            4.2,
            4.0,
            4.7,
            3.6,
            6.0,
            5.1,
            5.9,
            5.6,
            5.8,
            6.6,
            4.5,
            6.3,
            5.8,
            6.1,
            5.1,
            5.3,
            5.5,
            5.0,
            5.1,
        ],
        DIMENSIONS[3]: [
            0.2,
            0.2,
            0.2,
            0.2,
            0.2,
            0.4,
            0.3,
            0.2,
            0.2,
            0.1,
            0.2,
            0.2,
            0.1,
            0.1,
            0.2,
            1.4,
            1.5,
            1.5,
            1.3,
            1.5,
            1.3,
            1.6,
            1.0,
            1.3,
            1.4,
            1.0,
            1.5,
            1.0,
            1.4,
            1.3,
            2.5,
            1.9,
            2.1,
            1.8,
            2.2,
            2.1,
            1.7,
            1.8,
            1.8,
            2.5,
            2.0,
            1.9,
            2.1,
            2.0,
            2.4,
        ],
    }
)

# Plot: reads only df and the constants above
# Every dimension is min-max scaled to 0-1 so no variable's units squeeze the others flat
scaled = (df[DIMENSIONS] - df[DIMENSIONS].min()) / (df[DIMENSIONS].max() - df[DIMENSIONS].min())
species_list = df[SPECIES].drop_duplicates().tolist()

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=48,
    value_font_size=36,
    opacity=0.6,
    opacity_hover=1.0,
    stroke_width=4,
    guide_stroke_color=RULE,
    major_guide_stroke_color=RULE,
)

# pygal.XY with one interrupted series per species: the species' observations share one
# series (None breaks the line between flowers), so the legend holds one entry per species.
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="parallel-basic · python · pygal · anyplot.ai",
    x_title="Dimensions",
    y_title="Normalized value (0–1)",
    show_dots=False,
    show_y_guides=True,
    show_x_guides=True,  # faint vertical line at each dimension: the parallel axes
    x_label_rotation=30,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(species_list),
    legend_box_size=40,
    truncate_legend=-1,
    range=(0, 1),
    xrange=(0, len(DIMENSIONS) - 1),
    margin=60,
    margin_left=140,
    margin_right=260,
    spacing=30,
    show_legend=True,
    css=[
        "file://style.css",
        "file://graph.css",
        # the parallel axes: solid, strong vertical rules (at least 2:1 against the page), drawn behind the lines
        f"inline:.axis.x .guides path.line {{ stroke: {INK_MUTED} !important; stroke-width: 5; stroke-dasharray: none !important; opacity: 1; }}",
    ],
)

chart.x_labels = [{"value": i, "label": label} for i, label in enumerate(DIMENSIONS)]

for species in species_list:
    points = []
    for row_index in df.index[df[SPECIES] == species]:
        if points:
            points.append(None)
        for i, dim in enumerate(DIMENSIONS):
            if pd.isna(df.loc[row_index, dim]):
                points.append(None)  # a missing value breaks the line instead of drawing a zero
            else:
                tooltip = f"{species} · {dim}: {df.loc[row_index, dim]:.1f}"
                points.append({"value": (i, float(scaled.loc[row_index, dim])), "tooltip": tooltip})
    chart.add(species, points, allow_interruptions=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
