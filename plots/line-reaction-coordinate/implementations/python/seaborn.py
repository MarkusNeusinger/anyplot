"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

BRAND = "#009E73"  # Imprint position 1 — first (and only) data series
EA_COLOR = "#AE3030"  # Imprint position 5 — semantic red for activation barrier
DH_COLOR = "#4467A3"  # Imprint position 3 — blue for enthalpy change

sns.set_theme(
    context="notebook",
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
REACTION_COORD = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: Ea = 70 kJ/mol, dH = -30 kJ/mol
reaction_coord = np.linspace(0, 1, 1001)
# Each flank is one cosine S-sweep (one inflection, zero slope at both ends), so the peak is a smooth maximum
rise = np.clip((reaction_coord - 0.20) / 0.25, 0, 1)
fall = np.clip((reaction_coord - 0.45) / 0.30, 0, 1)
energy_values = 50.0 + 70.0 * (1 - np.cos(np.pi * rise)) / 2 - 100.0 * (1 - np.cos(np.pi * fall)) / 2
df = pd.DataFrame({REACTION_COORD: reaction_coord, ENERGY: energy_values})

# Plot: reads only df and the constants above
x_min, x_max = df[REACTION_COORD].min(), df[REACTION_COORD].max()
span = x_max - x_min
energy = df[ENERGY].to_numpy()
reactant_energy = energy[0]
product_energy = energy[-1]
ts_idx = int(np.nanargmax(energy))
transition_energy = energy[ts_idx]
ts_x = df[REACTION_COORD].iloc[ts_idx]
top = np.nanmax(energy)


def at(frac):
    """Reaction-coordinate position at a fraction of the data's x-range."""
    return x_min + frac * span


# Key state markers evaluated on the curve
key_x = np.array([at(0.05), ts_x, at(0.92)])
key_states = pd.DataFrame({REACTION_COORD: key_x, ENERGY: np.interp(key_x, df[REACTION_COORD], df[ENERGY])})

# Figure-level seaborn API — relplot for consistent figure layout management
g = sns.relplot(data=df, x=REACTION_COORD, y=ENERGY, kind="line", color=BRAND, linewidth=2.5, height=4.5, aspect=16 / 9)
g.figure.set_dpi(400)
g.figure.set_size_inches(8, 4.5)
g.figure.set_facecolor(PAGE_BG)
ax = g.axes.flat[0]
ax.set_facecolor(PAGE_BG)

# Seaborn scatter layer marking reactant, transition state, and product positions
sns.scatterplot(data=key_states, x=REACTION_COORD, y=ENERGY, color=BRAND, s=80, zorder=5, legend=False, ax=ax)

ax.fill_between(df[REACTION_COORD], df[ENERGY], alpha=0.08, color=BRAND, zorder=2)

# Horizontal dashed reference lines at reactant and product energy levels
ax.hlines(reactant_energy, xmin=at(-0.02), xmax=at(0.84), color=INK_SOFT, linestyle="--", linewidth=1.2, alpha=0.6)
ax.hlines(product_energy, xmin=at(0.82), xmax=at(1.02), color=INK_SOFT, linestyle="--", linewidth=1.2, alpha=0.6)

# Species labels — direct annotation on chart
ax.text(
    at(0.02),
    reactant_energy - 0.025 * top,
    f"Reactants\n({reactant_energy:.0f} kJ/mol)",
    fontsize=9,
    fontweight="bold",
    color=INK,
    va="top",
)
ax.text(
    at(0.98),
    product_energy - 0.025 * top,
    f"Products\n({product_energy:.0f} kJ/mol)",
    fontsize=9,
    fontweight="bold",
    color=INK,
    va="top",
    ha="right",
)
ax.text(
    ts_x,
    transition_energy + 0.017 * top,
    f"Transition State\n({transition_energy:.0f} kJ/mol)",
    fontsize=9,
    fontweight="bold",
    color=INK,
    va="bottom",
    ha="center",
)

# Activation energy arrow (Ea)
ea_x = at(0.12)
ax.annotate(
    "",
    xy=(ea_x, transition_energy),
    xytext=(ea_x, reactant_energy),
    arrowprops={
        "arrowstyle": "<|-|>,head_length=0.6,head_width=0.25",
        "color": EA_COLOR,
        "lw": 1.5,
        "shrinkA": 0,
        "shrinkB": 0,
    },
)
ax.text(
    ea_x + 0.02 * span,
    (reactant_energy + transition_energy) / 2,
    f"$E_a$ = {transition_energy - reactant_energy:.0f} kJ/mol",
    fontsize=8,
    color=EA_COLOR,
    fontweight="bold",
    ha="left",
    va="center",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
)

# Enthalpy change arrow (dH)
dh_x = at(0.82)
ax.annotate(
    "",
    xy=(dh_x, product_energy),
    xytext=(dh_x, reactant_energy),
    arrowprops={
        "arrowstyle": "<|-|>,head_length=0.6,head_width=0.25",
        "color": DH_COLOR,
        "lw": 1.5,
        "shrinkA": 0,
        "shrinkB": 0,
    },
)
ax.text(
    dh_x + 0.02 * span,
    (reactant_energy + product_energy) / 2,
    f"$\\Delta H$ = {product_energy - reactant_energy:.0f} kJ/mol",
    fontsize=8,
    color=DH_COLOR,
    fontweight="bold",
    ha="left",
    va="center",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
)

# Style
title = "line-reaction-coordinate · python · seaborn · anyplot.ai"
ax.set_xlabel(REACTION_COORD, fontsize=10, color=INK)
ax.set_ylabel(ENERGY, fontsize=10, color=INK)
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.set_xlim(at(-0.02), at(1.02))
ax.set_ylim(0, top * 1.21)
ax.set_xticks([])
ax.xaxis.grid(False)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

g.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
