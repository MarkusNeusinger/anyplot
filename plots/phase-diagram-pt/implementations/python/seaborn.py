""" anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-11-30
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    context="notebook",
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": INK,
        "grid.alpha": 0.15,
        "grid.linewidth": 0.6,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
SUBLIMATION = "Sublimation"  # solid-gas boundary
VAPORIZATION = "Vaporization"  # liquid-gas boundary
MELTING = "Melting"  # solid-liquid boundary
TRIPLE = "Triple Point"  # role: triple_point
CRITICAL = "Critical Point"  # role: critical_point
TRIPLE_COLOR = "#BD8233"  # Imprint ochre, semantic anchor for the triple point
CRITICAL_COLOR = "#AE3030"  # Imprint matte red, semantic anchor for the critical point

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Boundary"  # role: phase_boundary

# Data: replace this block with your own table, one row per curve point, curves in the order
# sublimation, vaporization, then any other; the triple and critical points are where the first two end
# Water phase diagram, Clausius-Clapeyron approximation
# Triple point: 273.16 K / 611.73 Pa; critical point: 647.1 K / 22.064 MPa
triple_T, triple_P = 273.16, 611.73
critical_T, critical_P = 647.1, 22_064_000.0
R = 8.314

T_sub = np.linspace(200, triple_T, 100)
P_sub = triple_P * np.exp((51059.0 / R) * (1 / triple_T - 1 / T_sub))

T_vap = np.linspace(triple_T, critical_T, 100)
P_vap = triple_P * np.exp((40660.0 / R) * (1 / triple_T - 1 / T_vap))
# Tilt the curve so it ends exactly at the critical point
P_vap = P_vap * (critical_P / P_vap[-1]) ** ((T_vap - triple_T) / (critical_T - triple_T))

# Water melting curve: anomalous negative slope (increasing pressure lowers melting point)
P_melt = np.logspace(np.log10(triple_P), np.log10(critical_P * 5), 100)
T_melt = triple_T + (-7.4e-8) * (P_melt - triple_P)

df = pd.concat(
    [
        pd.DataFrame({TEMPERATURE: T_sub, PRESSURE: P_sub, BOUNDARY: SUBLIMATION}),
        pd.DataFrame({TEMPERATURE: T_vap, PRESSURE: P_vap, BOUNDARY: VAPORIZATION}),
        pd.DataFrame({TEMPERATURE: T_melt, PRESSURE: P_melt, BOUNDARY: MELTING}),
    ],
    ignore_index=True,
)

# Plot
groups = df[BOUNDARY].unique()
sub = df[df[BOUNDARY] == groups[0]]
vap = df[df[BOUNDARY] == groups[min(1, len(groups) - 1)]]
tri_T, tri_P = sub[TEMPERATURE].iloc[-1], sub[PRESSURE].iloc[-1]
crit_T, crit_P = vap[TEMPERATURE].iloc[-1], vap[PRESSURE].iloc[-1]
points = pd.DataFrame({TEMPERATURE: [tri_T, crit_T], PRESSURE: [tri_P, crit_P], BOUNDARY: [TRIPLE, CRITICAL]})
t_min = df[TEMPERATURE].min() - 10
t_max = crit_T * 1.175
p_max = 10 ** np.ceil(np.log10(df[PRESSURE].max()))
p_min = 10 ** np.floor(np.log10(tri_P)) / 10

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.lineplot(
    data=df,
    x=TEMPERATURE,
    y=PRESSURE,
    hue=BOUNDARY,
    style=BOUNDARY,
    palette=IMPRINT_PALETTE[: len(groups)],
    linewidth=2.5,
    ax=ax,
)

# Subtle phase-region fills to visually separate regions
T_solid_ext = np.concatenate([[t_min], sub[TEMPERATURE]])
P_solid_ext = np.concatenate([[sub[PRESSURE].iloc[0]], sub[PRESSURE]])
ax.fill_between(T_solid_ext, P_solid_ext, p_max, color=IMPRINT_PALETTE[0], alpha=0.06, zorder=0)
gas_T = np.concatenate([sub[TEMPERATURE], vap[TEMPERATURE].iloc[1:]])
gas_P = np.concatenate([sub[PRESSURE], vap[PRESSURE].iloc[1:]])
ax.fill_between(gas_T, p_min, gas_P, color=IMPRINT_PALETTE[1], alpha=0.06, zorder=0)
ax.fill_between(vap[TEMPERATURE], vap[PRESSURE], crit_P, color=IMPRINT_PALETTE[2], alpha=0.06, zorder=0)
ax.fill_between([crit_T, t_max], crit_P, p_max, color=INK_MUTED, alpha=0.05, zorder=0)

# Mark triple point (ochre) and critical point (matte red)
sns.scatterplot(
    data=points,
    x=TEMPERATURE,
    y=PRESSURE,
    hue=BOUNDARY,
    style=BOUNDARY,
    palette={TRIPLE: TRIPLE_COLOR, CRITICAL: CRITICAL_COLOR},
    markers={TRIPLE: "o", CRITICAL: "D"},
    s=150,
    zorder=5,
    ax=ax,
    legend=False,
    edgecolors=PAGE_BG,
    linewidths=1.2,
)

ax.annotate(
    f"{TRIPLE}\n({tri_T:.0f} K, {tri_P:.0f} Pa)",
    xy=(tri_T, tri_P),
    xytext=(tri_T + 40, tri_P * 0.06),
    fontsize=8,
    color=TRIPLE_COLOR,
    arrowprops={"arrowstyle": "->", "color": TRIPLE_COLOR, "lw": 1.2},
    va="center",
)
ax.annotate(
    f"{CRITICAL}\n({crit_T:.0f} K, {crit_P / 1e6:.1f} MPa)",
    xy=(crit_T, crit_P),
    xytext=(crit_T - 120, crit_P * 7),
    fontsize=8,
    color=CRITICAL_COLOR,
    arrowprops={"arrowstyle": "->", "color": CRITICAL_COLOR, "lw": 1.2},
    va="center",
)

# Phase region labels, color-coordinated with boundary curves
ax.text(tri_T * 0.82, tri_P * 330, "SOLID", fontsize=10, fontweight="bold", color=IMPRINT_PALETTE[0], ha="center")
ax.text(tri_T * 1.43, tri_P * 0.25, "GAS", fontsize=10, fontweight="bold", color=IMPRINT_PALETTE[1], ha="center")
ax.text(tri_T * 1.8, crit_P * 0.6, "LIQUID", fontsize=10, fontweight="bold", color=IMPRINT_PALETTE[2], ha="center")
ax.text(
    crit_T * 1.06,
    crit_P * 10,
    "SUPERCRITICAL\nFLUID",
    fontsize=8,
    fontweight="bold",
    color=INK_MUTED,
    ha="center",
    va="center",
)

# Axes
ax.set_yscale("log")
ax.set_xlim(t_min, t_max)
ax.set_ylim(p_min, p_max)
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(PRESSURE, fontsize=10, color=INK)

title = "phase-diagram-pt · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

sns.despine(ax=ax)
ax.legend(fontsize=8, loc="lower right", framealpha=0.9, facecolor=ELEVATED_BG, edgecolor=INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
