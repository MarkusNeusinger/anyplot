"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Remove the script's own directory from sys.path so that `import matplotlib`
# resolves to the installed package rather than this file (which is named matplotlib.py).
sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — position 1 for main curve; semantic red for barrier
BRAND = "#009E73"  # Imprint palette position 1 — energy pathway curve
EA_COLOR = "#AE3030"  # Imprint matte red — semantic: activation barrier (cost)
DH_COLOR = "#4467A3"  # Imprint blue — thermodynamic enthalpy change

# Columns: set these to your table's column names
REACTION_COORDINATE = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("reaction.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
coord = np.linspace(0, 1, 500)
sigma = 0.13
baseline = 50.0 + (20.0 - 50.0) * (3 * coord**2 - 2 * coord**3)
peak_coord = 0.45
baseline_at_peak = 50.0 + (20.0 - 50.0) * (3 * peak_coord**2 - 2 * peak_coord**3)
bump = (120.0 - baseline_at_peak) * np.exp(-((coord - peak_coord) ** 2) / (2 * sigma**2))
df = pd.DataFrame({REACTION_COORDINATE: coord, ENERGY: baseline + bump})

# Plot: reads only df and the constants above
x = df[REACTION_COORDINATE].to_numpy()
energy = df[ENERGY].to_numpy()
x_min, x_max = np.nanmin(x), np.nanmax(x)
valid = energy[~np.isnan(energy)]
reactant_energy = valid[0]
product_energy = valid[-1]
peak_idx = np.nanargmax(np.where(np.isnan(x), np.nan, energy))
actual_peak = energy[peak_idx]
peak_x = x[peak_idx]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.plot(x, energy, color=BRAND, linewidth=3.5, zorder=3)
ax.fill_between(x, 0, energy, color=BRAND, alpha=0.09, zorder=2)

# Dashed reference lines at reactant and product energy levels
span = x_max - x_min
ea_x = x_min + 0.10 * span
dh_x = x_max + 0.02 * span
dash = {"colors": INK_MUTED, "linestyles": "--", "linewidth": 1.2, "alpha": 0.7}
ax.hlines(reactant_energy, x_min, x_min + 0.20 * span, **dash)
ax.hlines(reactant_energy, x_min + 0.80 * span, x_max + 0.08 * span, **dash)
ax.hlines(product_energy, x_min + 0.76 * span, x_max + 0.08 * span, **dash)

# Transition state marker
ax.scatter([peak_x], [actual_peak], s=120, color=EA_COLOR, zorder=4, edgecolors=PAGE_BG, linewidth=1.5)

# Direct labels for reactants, products, transition state
ax.text(
    x_min + 0.02 * span,
    reactant_energy - 3,
    f"Reactants\n({reactant_energy:.0f} kJ/mol)",
    fontsize=8,
    fontweight="medium",
    color=INK,
    va="top",
)
ax.text(
    x_min + 0.77 * span,
    product_energy - 3,
    f"Products\n({product_energy:.0f} kJ/mol)",
    fontsize=8,
    fontweight="medium",
    color=INK,
    va="top",
)
ax.text(
    peak_x,
    actual_peak + 4,
    "Transition State",
    fontsize=8,
    fontweight="medium",
    color=EA_COLOR,
    va="bottom",
    ha="center",
)

# Activation energy arrow (Ea) — vertical double-headed arrow from reactant level to TS
arrow_ea = FancyArrowPatch(
    (ea_x, reactant_energy),
    (ea_x, actual_peak),
    arrowstyle="<->",
    mutation_scale=14,
    linewidth=1.8,
    color=EA_COLOR,
    zorder=5,
)
ax.add_patch(arrow_ea)
ea_value = actual_peak - reactant_energy
ax.text(
    ea_x + 0.025 * span,
    reactant_energy + 0.8 * (actual_peak - reactant_energy),
    f"$E_a$ = {ea_value:.0f} kJ/mol",
    fontsize=8,
    fontweight="bold",
    color=EA_COLOR,
    ha="left",
    va="center",
    bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
)

# Enthalpy change arrow (ΔH) — vertical double-headed arrow on right
arrow_dh = FancyArrowPatch(
    (dh_x, reactant_energy),
    (dh_x, product_energy),
    arrowstyle="<->",
    mutation_scale=14,
    linewidth=1.8,
    color=DH_COLOR,
    zorder=5,
)
ax.add_patch(arrow_dh)
dh_value = product_energy - reactant_energy
ax.text(
    dh_x + 0.02 * span,
    (reactant_energy + product_energy) / 2,
    f"$\\Delta H$ = {dh_value:.0f} kJ/mol",
    fontsize=8,
    fontweight="bold",
    color=DH_COLOR,
    ha="left",
    va="center",
    bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
)

# Style
title = "line-reaction-coordinate · python · matplotlib · anyplot.ai"
ax.set_xlabel(REACTION_COORDINATE, fontsize=10, color=INK)
ax.set_ylabel(ENERGY, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.set_xlim(x_min - 0.05 * span, x_max + 0.22 * span)
ax.set_ylim(0, actual_peak * 1.18)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_xticks([])

fig.subplots_adjust(left=0.10, right=0.97, top=0.91, bottom=0.11)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
