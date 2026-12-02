"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # main curve, always the first series
LAVENDER = IMPRINT_PALETTE[1]  # yield point marker
BLUE = IMPRINT_PALETTE[2]  # fracture marker
RED = IMPRINT_PALETTE[4]  # UTS marker (semantic limit anchor)

# Constants
OFFSET = 0.002  # strain offset of the yield construction (0.2% offset method)

# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa
REGION = "Region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# One row per sample of a mild steel tensile test, ordered from the origin to fracture.
np.random.seed(42)
youngs_modulus = 210000  # MPa
yield_stress = 250  # MPa
uts = 400  # MPa
fracture_strain = 0.35
uts_strain = 0.22
yield_strain = yield_stress / youngs_modulus

strain_elastic = np.linspace(0, yield_strain, 60)
stress_elastic = youngs_modulus * strain_elastic

# Yield plateau (Lüders band, mild steel specific)
strain_plateau = np.linspace(yield_strain, 0.02, 30)
stress_plateau = np.full_like(strain_plateau, yield_stress) + np.random.normal(0, 1, len(strain_plateau))

# Strain hardening
strain_hardening = np.linspace(0.02, uts_strain, 120)
t = (strain_hardening - 0.02) / (uts_strain - 0.02)
stress_hardening = yield_stress + (uts - yield_stress) * (1 - (1 - t) ** 2.5)

# Necking (stress drops after UTS)
strain_necking = np.linspace(uts_strain, fracture_strain, 60)
t_neck = (strain_necking - uts_strain) / (fracture_strain - uts_strain)
stress_necking = uts - (uts - 300) * t_neck**1.5

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([strain_elastic, strain_plateau, strain_hardening, strain_necking]),
        STRESS: np.concatenate([stress_elastic, stress_plateau, stress_hardening, stress_necking]),
        REGION: ["Elastic"] * 60 + ["Yield Plateau"] * 30 + ["Strain Hardening"] * 120 + ["Necking"] * 60,
    }
)

# Plot: reads only df and the constants above
strain = df[STRAIN].to_numpy()
stress = df[STRESS].to_numpy()
regions = [(name, rows[STRAIN].to_numpy(), rows[STRESS].to_numpy()) for name, rows in df.groupby(REGION, sort=False)]
stress_top = np.nanmax(stress)
strain_end = np.nanmax(strain)

# Mechanical properties derived from the curve
elastic_strain, elastic_stress = regions[0][1], regions[0][2]
modulus = np.polyfit(elastic_strain, elastic_stress, 1)[0]
plateau_stress = float(np.median(regions[min(1, len(regions) - 1)][2]))
offset_yield_strain = OFFSET + plateau_stress / modulus
uts_idx = int(np.nanargmax(stress))
uts_strain_plot, uts_plot = strain[uts_idx], stress[uts_idx]
fracture_strain_plot, fracture_stress = strain[-1], stress[-1]

# 0.2% offset construction line, parallel to the elastic slope
offset_line_strain = np.linspace(OFFSET, offset_yield_strain, 50)
offset_line_stress = modulus * (offset_line_strain - OFFSET)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Main stress-strain curve — Imprint brand green (position 1)
ax.fill_between(strain, stress, alpha=0.06, color=BRAND, zorder=2)
ax.plot(
    strain,
    stress,
    linewidth=2.5,
    color=BRAND,
    zorder=5,
    path_effects=[pe.Stroke(linewidth=4, foreground=PAGE_BG), pe.Normal()],
)

# 0.2% offset reference line
ax.plot(
    offset_line_strain,
    offset_line_stress,
    linewidth=1.5,
    color=INK_SOFT,
    linestyle="--",
    zorder=4,
    label="0.2% Offset Line",
)

# Yield point marker and annotation (box sits above the curve, clear of the hardening branch)
ax.plot(
    offset_yield_strain,
    plateau_stress,
    "o",
    markersize=8,
    color=LAVENDER,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.5,
    zorder=6,
)
ax.annotate(
    "Yield Point\n(0.2% Offset)",
    xy=(offset_yield_strain, plateau_stress),
    xytext=(strain_end * 0.086, plateau_stress * 1.48),
    fontsize=7,
    color=LAVENDER,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": LAVENDER, "lw": 1.2},
    bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": LAVENDER, "alpha": 0.85},
)

# UTS marker and annotation
ax.plot(uts_strain_plot, uts_plot, "o", markersize=8, color=RED, markeredgecolor=PAGE_BG, markeredgewidth=1.5, zorder=6)
ax.annotate(
    "UTS",
    xy=(uts_strain_plot, uts_plot),
    xytext=(uts_strain_plot + strain_end * 0.057, uts_plot + stress_top * 0.05),
    fontsize=7,
    color=RED,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": RED, "lw": 1.2},
)

# Fracture marker and annotation
ax.plot(
    fracture_strain_plot,
    fracture_stress,
    "X",
    markersize=10,
    color=BLUE,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.5,
    zorder=6,
)
ax.annotate(
    "Fracture",
    xy=(fracture_strain_plot, fracture_stress),
    xytext=(fracture_strain_plot - strain_end * 0.029, fracture_stress - stress_top * 0.125),
    fontsize=7,
    color=BLUE,
    fontweight="bold",
    arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.2},
)

# Region shading (axvspan) and labels, one per region of the table
region_colors = [BRAND, LAVENDER, BRAND, BLUE]
region_alphas = [0.07, 0.05, 0.04, 0.04]
for i, (name, x_vals, y_vals) in enumerate(regions):
    x0, x1 = x_vals.min(), x_vals.max()
    ax.axvspan(
        x0, x1, alpha=region_alphas[i % len(region_alphas)], color=region_colors[i % len(region_colors)], zorder=1
    )
    if i == 0:
        # Elastic zone is too narrow for a direct label: annotate with an arc arrow
        ax.annotate(
            name,
            xy=(x1 / 2, modulus * x1 / 2),
            xytext=(strain_end * 0.115, stress_top * 0.15),
            fontsize=8,
            color=region_colors[i % len(region_colors)],
            fontstyle="italic",
            fontweight="semibold",
            arrowprops={
                "arrowstyle": "->",
                "color": region_colors[i % len(region_colors)],
                "lw": 0.8,
                "connectionstyle": "arc3,rad=0.2",
            },
        )
    else:
        label = name.replace(" ", "\n") if i == 1 else name
        # The narrow plateau label starts right of the steep elastic line instead of centering on it;
        # every label sits just under the part of the curve it names
        x_label = x0 + 0.2 * (x1 - x0) if i == 1 else (x0 + x1) / 2
        ax.text(
            x_label,
            np.interp(x_label, x_vals, y_vals) - stress_top * 0.12,
            label,
            fontsize=8,
            ha="left" if i == 1 else "center",
            color=region_colors[i % len(region_colors)],
            fontstyle="italic",
            alpha=0.9,
        )

# Elastic modulus annotation box
mid_elastic = len(elastic_strain) // 3
ax.annotate(
    f"E = {modulus:,.0f} MPa",
    xy=(elastic_strain[mid_elastic], elastic_stress[mid_elastic]),
    xytext=(strain_end * 0.086, stress_top * 0.375),
    fontsize=7,
    color=INK,
    fontweight="semibold",
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "lw": 1.0},
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# Style — axis labels, title, ticks, spines, grid
title = "line-stress-strain · python · matplotlib · anyplot.ai"
ax.set_xlabel(STRAIN, fontsize=10, color=INK)
ax.set_ylabel(STRESS, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", pad=20, color=INK)
ax.text(
    0.5,
    1.015,
    f"Mild Steel Tensile Test — E = {modulus / 1000:.0f} GPa, σᵧ = {plateau_stress:.0f} MPa, UTS = {uts_plot:.0f} MPa",
    transform=ax.transAxes,
    fontsize=8,
    ha="center",
    color=INK_MUTED,
    fontstyle="italic",
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
for spine in ["top", "right"]:
    ax.spines[spine].set_visible(False)
for spine in ["bottom", "left"]:
    ax.spines[spine].set_linewidth(0.8)
    ax.spines[spine].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.xaxis.grid(True, alpha=0.08, linewidth=0.5, color=INK)
ax.set_xlim(-strain_end * 0.03, strain_end * 1.143)
ax.set_ylim(-stress_top * 0.025, stress_top * 1.175)

leg = ax.legend(fontsize=8, loc="center right", framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.87, bottom=0.12)

# Save — no bbox_inches='tight' (would trim canvas away from 3200×1800 target)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
