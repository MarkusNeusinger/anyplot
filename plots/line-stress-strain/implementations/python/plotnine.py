""" anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict between plotnine.py script and plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
REGION_ALPHA = 0.18 if THEME == "light" else 0.13

# Imprint palette — position 1 is always the first categorical series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
OFFSET = 0.002  # the 0.2 % offset of the yield definition

# Columns: set these to your table's column names
STRAIN = "Engineering strain"  # role: strain
STRESS = "Engineering stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
youngs_modulus = 210000  # MPa
yield_stress = 250  # MPa
uts = 400  # MPa
fracture_strain = 0.35
necking_strain = 0.22

# Elastic region
elastic_strain = np.linspace(0, yield_stress / youngs_modulus, 40)
elastic_stress = youngs_modulus * elastic_strain

# Yield plateau
plateau_strain = np.linspace(elastic_strain[-1], 0.025, 15)
plateau_stress = np.full_like(plateau_strain, yield_stress)

# Strain hardening (power law)
hardening_strain = np.linspace(0.025, necking_strain, 80)
hardening_stress = yield_stress + (uts - yield_stress) * ((hardening_strain - 0.025) / (necking_strain - 0.025)) ** 0.45

# Necking to fracture
necking_strain_vals = np.linspace(necking_strain, fracture_strain, 40)
necking_stress = (
    uts - (uts - 320) * ((necking_strain_vals - necking_strain) / (fracture_strain - necking_strain)) ** 1.3
)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([elastic_strain, plateau_strain[1:], hardening_strain[1:], necking_strain_vals[1:]]),
        STRESS: np.concatenate([elastic_stress, plateau_stress[1:], hardening_stress[1:], necking_stress[1:]]),
    }
)

# Plot: reads only df and the constants above
strain = df[STRAIN].to_numpy()
stress = df[STRESS].to_numpy()

# Elastic modulus from the first linear segment
modulus = (stress[1] - stress[0]) / (strain[1] - strain[0])

# Yield point: first crossing of the curve by the offset line, interpolated
gap = modulus * (strain - OFFSET) - stress
cross = int(np.argmax(gap >= 0))
frac = -gap[cross - 1] / (gap[cross] - gap[cross - 1])
yield_x = strain[cross - 1] + frac * (strain[cross] - strain[cross - 1])
yield_y = stress[cross - 1] + frac * (stress[cross] - stress[cross - 1])
elastic_end = yield_x - OFFSET

# UTS at the highest stress, fracture at the last row
uts_idx = int(np.nanargmax(stress))
uts_x, uts_y = strain[uts_idx], stress[uts_idx]
frac_x, frac_y = strain[-1], stress[-1]

# Axis extents from the data
x_lo, x_hi = float(np.nanmin(strain)), float(np.nanmax(strain)) * 1.09
y_lo, y_hi = float(np.nanmin(stress)), float(np.nanmax(stress)) * 1.15

# Offset construction line: parallel to the elastic slope, shifted by OFFSET along the strain axis
offset_top = yield_y * 1.2
offset_end_x = offset_top / modulus + OFFSET

points = pd.DataFrame({STRAIN: [yield_x, uts_x, frac_x], STRESS: [yield_y, uts_y, frac_y]})


def curve_at(x):
    return float(np.interp(x, strain, stress))


plot = (
    ggplot()
    # Three region shadings: elastic, plastic (strain hardening), necking
    + annotate("rect", xmin=x_lo, xmax=elastic_end, ymin=y_lo, ymax=y_hi, alpha=REGION_ALPHA, fill=IMPRINT_PALETTE[2])
    + annotate("rect", xmin=elastic_end, xmax=uts_x, ymin=y_lo, ymax=y_hi, alpha=REGION_ALPHA, fill=IMPRINT_PALETTE[3])
    + annotate("rect", xmin=uts_x, xmax=frac_x, ymin=y_lo, ymax=y_hi, alpha=REGION_ALPHA, fill=IMPRINT_PALETTE[4])
    # Main stress-strain curve (Imprint position 1)
    + geom_line(df, aes(x=STRAIN, y=STRESS), color=IMPRINT_PALETTE[0], size=1.2)
    # 0.2% offset construction line
    + annotate(
        "segment",
        x=OFFSET,
        xend=offset_end_x,
        y=y_lo,
        yend=offset_top,
        color=IMPRINT_PALETTE[4],
        size=0.7,
        linetype="dashed",
    )
    + annotate(
        "text",
        x=x_hi * 0.03,
        y=y_hi * 0.115,
        label="0.2% offset",
        size=5.0,
        color=INK_SOFT,
        fontstyle="italic",
        ha="left",
    )
    # Critical point markers: yield, UTS, fracture
    + geom_point(points, aes(x=STRAIN, y=STRESS), color=IMPRINT_PALETTE[4], size=3.5)
    + annotate(
        "text",
        x=yield_x + x_hi * 0.03,
        y=yield_y - y_hi * 0.1,
        ha="left",
        label="Yield point\n(0.2% offset)",
        size=5.0,
        color=INK,
        fontweight="bold",
    )
    + annotate("text", x=uts_x, y=uts_y + y_hi * 0.06, label="UTS", size=5.0, color=INK, fontweight="bold")
    + annotate(
        "text",
        x=frac_x - x_hi * 0.035,
        y=frac_y + y_hi * 0.06,
        label="Fracture",
        size=5.0,
        color=INK,
        fontweight="bold",
    )
    # Region labels, each at the part of the curve it names
    + annotate(
        "text", x=x_hi * 0.01, y=y_hi * 0.76, ha="left", label="Elastic", size=5.0, color=INK_SOFT, fontstyle="italic"
    )
    + annotate(
        "text",
        x=(elastic_end + uts_x) / 2,
        y=curve_at((elastic_end + uts_x) / 2) - y_hi * 0.14,
        label="Strain\nhardening",
        size=5.0,
        color=INK_SOFT,
        fontstyle="italic",
    )
    + annotate(
        "text",
        x=(uts_x + frac_x) / 2,
        y=curve_at((uts_x + frac_x) / 2) + y_hi * 0.09,
        label="Necking",
        size=5.0,
        color=INK_SOFT,
        fontstyle="italic",
    )
    # Elastic modulus as text annotation
    + annotate(
        "text",
        x=x_hi * 0.075,
        y=y_hi * 0.32,
        ha="left",
        label=f"E = {modulus / 1000:.0f} GPa",
        size=5.0,
        color=IMPRINT_PALETTE[2],
        fontweight="bold",
    )
    + labs(title="line-stress-strain · python · plotnine · anyplot.ai")
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(xlim=(x_lo, x_hi), ylim=(y_lo, y_hi))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK, weight="bold"),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_line=element_line(color=INK_SOFT),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
