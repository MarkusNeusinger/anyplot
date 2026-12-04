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
UTS_COLOR = IMPRINT_PALETTE[3]  # ochre: UTS reads apart from the yield dot
FRACTURE_COLOR = IMPRINT_PALETTE[4]  # red: semantic anchor for failure

# Constants
OFFSET_STRAIN = 0.002  # the 0.2% offset of the yield method
CONSTRUCTION_SHARE = 1.2  # tangent and offset lines run to this share of the yield stress

# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test: elastic line, Luders plateau, strain hardening, necking to fracture
np.random.seed(42)
youngs_modulus, yield_plateau, uts, fracture = 200_000.0, 250.0, 400.0, 330.0
plateau_end, uts_strain, fracture_strain = 0.02, 0.21, 0.30
elastic_end = yield_plateau / youngs_modulus

elastic_strain = np.linspace(0, elastic_end, 20)
plateau_strain = np.linspace(elastic_end, plateau_end, 40)
hardening_strain = np.linspace(plateau_end, uts_strain, 140)
necking_strain = np.linspace(uts_strain, fracture_strain, 60)

hardening_progress = (hardening_strain - plateau_end) / (uts_strain - plateau_end)
necking_progress = (necking_strain - uts_strain) / (fracture_strain - uts_strain)
elastic_stress = youngs_modulus * elastic_strain
plateau_stress = yield_plateau + np.random.normal(0, 1.5, plateau_strain.size)
hardening_stress = yield_plateau + (uts - yield_plateau) * hardening_progress**0.4
hardening_stress += np.random.normal(0, 1.5, hardening_strain.size)
necking_stress = uts - (uts - fracture) * necking_progress**1.3 + np.random.normal(0, 1.5, necking_strain.size)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain, hardening_strain, necking_strain]),
        STRESS: np.concatenate([elastic_stress, plateau_stress, hardening_stress, necking_stress]),
        REGION: ["Elastic"] * 20 + ["Plastic (Strain Hardening)"] * 180 + ["Necking"] * 60,
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[STRAIN, STRESS])  # a missing sample draws nothing
strain, stress = df[STRAIN].to_numpy(dtype=float), df[STRESS].to_numpy(dtype=float)
elastic = df[REGION].eq(df[REGION].iloc[0]).fillna(False).to_numpy(dtype=bool)

# Elastic modulus: slope of the elastic rows; yield: where the shifted line meets the curve
modulus = np.polyfit(strain[elastic], stress[elastic], 1)[0]
gap = modulus * (strain - OFFSET_STRAIN) - stress
cross = int(np.argmax((gap >= 0) & ~elastic))
share = gap[cross - 1] / (gap[cross - 1] - gap[cross])
yield_strain = strain[cross - 1] + share * (strain[cross] - strain[cross - 1])
yield_stress = stress[cross - 1] + share * (stress[cross] - stress[cross - 1])
peak = int(np.argmax(stress))
construction_top = yield_stress * CONSTRUCTION_SHARE
strain_top, stress_top = strain.max(), stress.max()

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
    colors=(IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], IMPRINT_PALETTE[2], INK, INK_MUTED, INK, UTS_COLOR, FRACTURE_COLOR),
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_colors=(INK,) * 8,
    value_font_size=40,
    value_label_font_size=44,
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
    legend_at_bottom_columns=3,
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    print_labels=True,
    margin=70,
    margin_bottom=150,
    margin_left=210,
    xrange=(0, strain_top * 1.1),
    range=(0, stress_top * 1.12),
    x_labels=[round(v, 2) for v in np.linspace(0, strain_top, 7)],
    x_labels_major_count=7,
    show_minor_x_labels=False,
    truncate_legend=-1,
)

# The curve in its three regions; each region starts where the previous one ended,
# and one point per region carries its name where the curve is
previous = None
for name, rows in df.groupby(REGION, sort=False):
    points = [(float(s), float(v)) for s, v in zip(rows[STRAIN], rows[STRESS], strict=True)]
    middle = len(points) // 8  # a point where the label clears the curve below it
    points[middle] = {"value": points[middle], "label": name.split(" (")[0]}
    chart.add(name, ([previous] if previous else []) + points, stroke_style={"width": 5}, show_dots=True, dots_size=0)
    previous = points[-1]["value"] if isinstance(points[-1], dict) else points[-1]

# 0.2% offset construction: the elastic-modulus tangent and its twin shifted by the offset strain
chart.add(
    f"Elastic Modulus (E ≈ {modulus / 1000:.0f} GPa)",
    [(0, 0), (construction_top / modulus, construction_top)],
    stroke_style={"width": 4, "dasharray": "18, 14"},
)
chart.add(
    f"{OFFSET_STRAIN * 100:.1f}% Offset Line",
    [(OFFSET_STRAIN, 0), (OFFSET_STRAIN + construction_top / modulus, construction_top)],
    stroke_style={"width": 4, "dasharray": "18, 14"},
)

# Critical points, each at its data value and named in the legend with its stress
for name, point in (
    (f"Yield Point (0.2% Offset) — {yield_stress:.0f} MPa", (yield_strain, yield_stress)),
    (f"Ultimate Tensile Strength — {stress[peak]:.0f} MPa", (strain[peak], stress[peak])),
    (f"Fracture Point — {stress[-1]:.0f} MPa", (strain[-1], stress[-1])),
):
    chart.add(name, [(float(point[0]), float(point[1]))], show_dots=True, dots_size=12, stroke=False)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
