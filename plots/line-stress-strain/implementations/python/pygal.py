"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: pygal 3.1.3 | Python 3.13.15
Quality: pending | Created: 2026-08-24
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
OFFSET_STRAIN = 0.002  # the 0.2% offset of the yield method
LABEL_SHARES = (0.8, 0.45, 0.0)  # where along each region, in order, its name sits: 0 is its first sample, 1 its last

# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test: elastic line, Luders plateau, strain hardening, necking to fracture
rng = np.random.default_rng(42)
youngs_modulus = 200_000  # MPa (200 GPa)
yield_level, uts_level, fracture_level = 250.0, 400.0, 330.0
elastic_end, plateau_end, uts_strain, fracture_strain = 250.0 / youngs_modulus, 0.02, 0.21, 0.30

elastic_strain = np.linspace(0, elastic_end, 20)
elastic_stress = youngs_modulus * elastic_strain

plateau_strain = np.linspace(elastic_end, plateau_end, 40)
plateau_stress = yield_level + rng.normal(0, 1.5, plateau_strain.size)

hardening_strain = np.linspace(plateau_end, uts_strain, 140)
progress = (hardening_strain - plateau_end) / (uts_strain - plateau_end)
hardening_stress = yield_level + (uts_level - yield_level) * progress**0.4 + rng.normal(0, 1.5, progress.size)

necking_strain = np.linspace(uts_strain, fracture_strain, 60)
progress = (necking_strain - uts_strain) / (fracture_strain - uts_strain)
necking_stress = uts_level - (uts_level - fracture_level) * progress**1.3 + rng.normal(0, 1.5, progress.size)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain, hardening_strain, necking_strain]),
        STRESS: np.concatenate([elastic_stress, plateau_stress, hardening_stress, necking_stress]),
        REGION: ["Elastic"] * 20 + ["Plastic (Strain Hardening)"] * 180 + ["Necking"] * 60,
    }
)

# Plot: everything below derives from df
regions = df[REGION].unique().tolist()  # in the data's order: elastic first, then the plastic region, then necking
elastic = df[df[REGION] == regions[0]]
modulus = np.polyfit(elastic[STRAIN], elastic[STRESS], 1)[0]  # slope of the elastic region, MPa per unit strain

# Yield: first sample where the curve falls to the offset line (parallel to the elastic slope, shifted right)
below_offset = df[STRESS].to_numpy() <= modulus * (df[STRAIN].to_numpy() - OFFSET_STRAIN)
yield_row = df.iloc[int(np.argmax(below_offset))]
uts_row = df.loc[df[STRESS].idxmax()]
fracture_row = df.iloc[-1]

# Construction lines run from the strain axis up to the curve and a little past the yield point
line_top = yield_row[STRESS] * 1.2
tangent = [(0, 0), (line_top / modulus, line_top)]
offset_line = [(OFFSET_STRAIN, 0), (OFFSET_STRAIN + line_top / modulus, line_top)]

title = "line-stress-strain · python · pygal · anyplot.ai"
title_font_size = 66 if len(title) <= 67 else max(44, round(66 * 67 / len(title)))

# Series colors follow the chart.add() order below; the dashed lines and the yield dot take chrome tokens
series_colors = (
    IMPRINT_PALETTE[0],
    IMPRINT_PALETTE[1],
    IMPRINT_PALETTE[2],
    INK,
    INK_MUTED,
    IMPRINT_PALETTE[5],
    IMPRINT_PALETTE[3],
    IMPRINT_PALETTE[4],
)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    title_font_size=title_font_size,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=44,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=(INK,) * 8,
    stroke_width=5,
)

x_top = np.ceil(df[STRAIN].max() * 20) / 20
y_top = np.ceil(df[STRESS].max() * 1.12 / 20) * 20

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=STRAIN,
    y_title=STRESS,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    print_labels=True,
    margin=70,
    margin_bottom=150,
    margin_left=190,
    xrange=(0, x_top),
    range=(0, y_top),
    x_labels=[round(v, 2) for v in np.linspace(0, x_top, 7)],
    x_labels_major_count=7,
    show_minor_x_labels=False,
    truncate_legend=-1,
)

# The curve in three regions; one point of each carries the region's name as a label at the curve
for i, region in enumerate(regions):
    part = df[df[REGION] == region]
    points = [{"value": (float(s), float(v))} for s, v in zip(part[STRAIN], part[STRESS], strict=False)]
    points[min(int(len(points) * LABEL_SHARES[i % len(LABEL_SHARES)]), len(points) - 1)]["label"] = region.split(" (")[
        0
    ]
    chart.add(region, points, stroke_style={"width": 5}, show_dots=True, dots_size=0.1)

# 0.2% offset construction: elastic-modulus tangent and its twin shifted by 0.002 strain
chart.add(f"Elastic Modulus (E ≈ {modulus / 1000:.0f} GPa)", tangent, stroke_style={"width": 4, "dasharray": "18, 14"})
chart.add("0.2% Offset Line", offset_line, stroke_style={"width": 4, "dasharray": "18, 14"})

# Critical points, read from the data
for name, row in (
    ("Yield Point (0.2% Offset)", yield_row),
    ("Ultimate Tensile Strength", uts_row),
    ("Fracture Point", fracture_row),
):
    chart.add(
        f"{name} — {row[STRESS]:.0f} MPa",
        [(float(row[STRAIN]), float(row[STRESS]))],
        show_dots=True,
        dots_size=13,
        stroke=False,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
