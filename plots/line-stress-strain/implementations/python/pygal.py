"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: pygal 3.1.3 | Python 3.13.15
Quality: pending | Updated: 2026-12-03
"""

import os

import cairosvg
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
OFFSET_STRAIN = 0.002  # the 0.2% offset of the offset-yield method

# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv").
# Mild steel tensile test: elastic region, Luders plateau, strain hardening, necking to fracture.
np.random.seed(42)
youngs_modulus = 200_000  # MPa (200 GPa)
elastic_limit = 250.0 / youngs_modulus
plateau_end, uts_strain, fracture_strain = 0.02, 0.21, 0.30
uts_stress, fracture_stress = 400.0, 330.0

elastic_strain = np.linspace(0, elastic_limit, 20)
elastic_stress = youngs_modulus * elastic_strain

plateau_strain = np.linspace(elastic_limit, plateau_end, 40)
plateau_stress = 250.0 + np.random.normal(0, 1.5, plateau_strain.size)

hardening_strain = np.linspace(plateau_end, uts_strain, 140)
hardening_progress = (hardening_strain - plateau_end) / (uts_strain - plateau_end)
hardening_stress = 250.0 + (uts_stress - 250.0) * hardening_progress**0.4
hardening_stress += np.random.normal(0, 1.5, hardening_strain.size)

necking_strain = np.linspace(uts_strain, fracture_strain, 60)
necking_progress = (necking_strain - uts_strain) / (fracture_strain - uts_strain)
necking_stress = uts_stress - (uts_stress - fracture_stress) * necking_progress**1.3
necking_stress += np.random.normal(0, 1.5, necking_strain.size)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain, hardening_strain, necking_strain]),
        STRESS: np.concatenate([elastic_stress, plateau_stress, hardening_stress, necking_stress]),
        REGION: ["Elastic"] * 20 + ["Plastic (Strain Hardening)"] * 180 + ["Necking"] * 60,
    }
)

# Plot: reads only df and the constants above
regions = list(dict.fromkeys(df[REGION]))
elastic = df[df[REGION] == regions[0]]

# Elastic modulus: least-squares slope through the origin over the elastic region
modulus = float((elastic[STRAIN] * elastic[STRESS]).sum() / (elastic[STRAIN] ** 2).sum())

# 0.2% offset yield: first sample where the curve falls to or below the offset line
gap = df[STRESS] - modulus * (df[STRAIN] - OFFSET_STRAIN)
crossing = df.index[(gap <= 0) & (df[STRAIN] > OFFSET_STRAIN)][0]
yield_strain, yield_stress = float(df.loc[crossing, STRAIN]), float(df.loc[crossing, STRESS])
uts_row = df.loc[df[STRESS].idxmax()]
fracture_row = df.iloc[-1]

# Construction lines: the elastic tangent and its twin shifted by the offset, capped at the same stress
cap = 1.2 * yield_stress
tangent = [(0, 0), (cap / modulus, cap)]
offset_line = [(OFFSET_STRAIN, 0), (OFFSET_STRAIN + cap / modulus, cap)]

# Series colors follow the exact chart.add() order below
series_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(regions))] + [
    INK,  # elastic-modulus tangent
    INK_MUTED,  # offset line
    INK,  # yield point
    IMPRINT_PALETTE[3],  # ultimate tensile strength
    IMPRINT_PALETTE[4],  # fracture point (semantic red)
]

# Title - fontsize scales down only if the string exceeds the ~67-char baseline
title = "line-stress-strain · python · pygal · anyplot.ai"
title_font_size = 66 if len(title) <= 67 else max(44, round(66 * 67 / len(title)))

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
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
)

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
    margin=110,
    margin_bottom=90,
    margin_left=210,
    margin_right=90,
    xrange=(0, df[STRAIN].max() * 1.1),
    range=(0, df[STRESS].max() * 1.1),
    x_labels_major_count=7,
    show_minor_x_labels=False,
    truncate_legend=-1,
)
chart.x_labels = np.linspace(0, df[STRAIN].max(), 7).round(2).tolist()

# The curve, one series per labeled mechanical region
for region in regions:
    part = df[df[REGION] == region]
    chart.add(
        region,
        list(zip(part[STRAIN].astype(float), part[STRESS].astype(float), strict=True)),
        stroke_style={"width": 5},
    )

# 0.2% offset construction: elastic-modulus tangent and its 0.002-strain-shifted twin
chart.add(f"Elastic Modulus (E ≈ {modulus / 1000:.0f} GPa)", tangent, stroke_style={"width": 4, "dasharray": "18, 14"})
chart.add("0.2% Offset Line", offset_line, stroke_style={"width": 4, "dasharray": "18, 14"})

# Critical points
chart.add(
    f"Yield Point (0.2% Offset) — {yield_stress:.0f} MPa",
    [(yield_strain, yield_stress)],
    show_dots=True,
    dots_size=11,
    stroke=False,
)
chart.add(
    f"Ultimate Tensile Strength — {uts_row[STRESS]:.0f} MPa",
    [(uts_row[STRAIN], uts_row[STRESS])],
    show_dots=True,
    dots_size=11,
    stroke=False,
)
chart.add(
    f"Fracture Point — {fracture_row[STRESS]:.0f} MPa",
    [(fracture_row[STRAIN], fracture_row[STRESS])],
    show_dots=True,
    dots_size=11,
    stroke=False,
)

# Save
svg_markup = chart.render()
cairosvg.svg2png(bytestring=svg_markup, write_to=f"plot-{THEME}.png", output_width=3200, output_height=1800)
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(svg_markup)
