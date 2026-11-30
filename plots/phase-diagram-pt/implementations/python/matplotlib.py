"""anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — positions used by semantic role
# 1=green (boundary curves + liquid region), 3=blue (solid/ice), 4=ochre (supercritical),
# 5=red (key point markers), 6=cyan (gas/atmosphere)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase boundary"  # role: phase_boundary
TRIPLE_POINT = "Triple point"  # role: triple_point
CRITICAL_POINT = "Critical point"  # role: critical_point

# Data: water phase diagram from real constants; replace with your own table of boundary points,
# for example df = pd.read_csv("phase_boundaries.csv"), flagging the triple and critical point rows
gas_constant = 8.314  # J/(mol·K)
t_triple, p_triple = 273.16, 611.73  # triple point of water
t_critical, p_critical = 647.1, 22.064e6  # critical point of water
L_sub, L_vap = 51059, 40670  # J/mol, enthalpies of sublimation and vaporization
T_sg = np.linspace(200, t_triple, 80)  # solid-gas (Clausius-Clapeyron)
T_lg = np.linspace(t_triple, t_critical, 100)  # liquid-gas, ends at the critical point
T_sl = np.linspace(t_triple, 240, 100)  # solid-liquid: water's negative slope
P_sg = p_triple * np.exp((L_sub / gas_constant) * (1 / t_triple - 1 / T_sg))
P_lg = p_triple * np.exp((L_vap / gas_constant) * (1 / t_triple - 1 / T_lg))
P_lg[-1] = p_critical  # the curve ends exactly on the critical point
P_sl = p_triple + (T_sl - t_triple) * (-1.4e7)
df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([T_sg, T_lg, T_sl]),
        PRESSURE: np.concatenate([P_sg, P_lg, P_sl]),
        BOUNDARY: ["solid-gas"] * len(T_sg) + ["liquid-gas"] * len(T_lg) + ["solid-liquid"] * len(T_sl),
        TRIPLE_POINT: [False] * len(T_sg) + [True] + [False] * (len(T_lg) + len(T_sl) - 1),
        CRITICAL_POINT: [False] * len(T_sg) + [False] * (len(T_lg) - 1) + [True] + [False] * len(T_sl),
    }
)

# Plot: reads only df and the constants above
# Tell the boundaries apart by structure: the liquid-gas curve reaches the highest temperature (it
# ends at the critical point), the solid-gas curve starts at the lowest, the remaining one is melting
curves = {
    name: rows.dropna(subset=[TEMPERATURE, PRESSURE]).sort_values(TEMPERATURE)
    for name, rows in df.groupby(BOUNDARY, sort=False)
}
liquid_gas_name = max(curves, key=lambda name: curves[name][TEMPERATURE].max())
others = [name for name in curves if name != liquid_gas_name]
solid_gas_name = min(others, key=lambda name: curves[name][TEMPERATURE].min())
solid_liquid = pd.concat([curves[name] for name in others if name != solid_gas_name]).sort_values(
    TEMPERATURE, ascending=False
)
T_solid_gas, P_solid_gas = curves[solid_gas_name][TEMPERATURE].to_numpy(), curves[solid_gas_name][PRESSURE].to_numpy()
T_liquid_gas = curves[liquid_gas_name][TEMPERATURE].to_numpy()
P_liquid_gas = curves[liquid_gas_name][PRESSURE].to_numpy()
triple_T, triple_P = T_liquid_gas[0], P_liquid_gas[0]
critical_T, critical_P = T_liquid_gas[-1], P_liquid_gas[-1]
# the melting curve runs from the triple point toward lower temperature
T_solid_liquid, P_solid_liquid = solid_liquid[TEMPERATURE].to_numpy(), solid_liquid[PRESSURE].to_numpy()

# Plot — landscape canvas: 3200 × 1800 px
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.set_yscale("log")
x_min, x_max = df[TEMPERATURE].min() * 0.9, critical_T * 1.24
y_min, y_max = triple_P / 60, critical_P * 22.7
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)

# Phase region fills — Imprint palette at low alpha, semantic color mapping
# gas → cyan (atmosphere), liquid → green (water/life), solid → blue (ice), supercritical → ochre (heat)
gas_T = np.concatenate([T_solid_gas, T_liquid_gas])
gas_P = np.concatenate([P_solid_gas, P_liquid_gas])
ax.fill_between(gas_T, y_min, gas_P, color=IMPRINT_PALETTE[5], alpha=0.20, zorder=1)

ax.fill_between(T_liquid_gas, P_liquid_gas, y_max, color=IMPRINT_PALETTE[0], alpha=0.20, zorder=1)

solid_T = np.concatenate([[x_min], T_solid_gas, T_solid_liquid[::-1], [T_solid_liquid[-1]], [x_min]])
solid_P = np.concatenate([[P_solid_gas[0]], P_solid_gas, P_solid_liquid[::-1], [y_max], [y_max]])
ax.fill(solid_T, solid_P, color=IMPRINT_PALETTE[2], alpha=0.20, zorder=1)

ax.fill_between([critical_T, x_max], critical_P, y_max, color=IMPRINT_PALETTE[3], alpha=0.20, zorder=1)

# Dashed reference lines at the critical point
ax.axhline(critical_P, color=INK_MUTED, linewidth=0.8, linestyle=(0, (5, 5)), alpha=0.4, zorder=2)
ax.axvline(critical_T, color=INK_MUTED, linewidth=0.8, linestyle=(0, (5, 5)), alpha=0.4, zorder=2)

# Phase boundary curves — all Imprint brand green (single boundary type)
text_outline = [pe.withStroke(linewidth=3, foreground=PAGE_BG)]
curve_color = IMPRINT_PALETTE[0]  # #009E73
ax.plot(T_solid_gas, P_solid_gas, color=curve_color, linewidth=2.5, zorder=3)
ax.plot(T_liquid_gas, P_liquid_gas, color=curve_color, linewidth=2.5, zorder=3)
ax.plot(T_solid_liquid, P_solid_liquid, color=curve_color, linewidth=2.5, zorder=3)

# Special point markers — matte red (semantic: significant physical states)
pt_color = IMPRINT_PALETTE[4]  # #AE3030
ax.scatter(triple_T, triple_P, s=120, color=pt_color, edgecolors=PAGE_BG, linewidth=1.5, zorder=5)
ax.scatter(critical_T, critical_P, s=120, color=pt_color, edgecolors=PAGE_BG, linewidth=1.5, zorder=5)

# Annotations for key points
ax.annotate(
    f"Triple Point\n({triple_T:.2f} K, {triple_P:.2f} Pa)",
    xy=(triple_T, triple_P),
    xytext=(38, -30),
    textcoords="offset points",
    fontsize=8,
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.0},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.85, "pad": 2, "boxstyle": "round,pad=0.3"},
    zorder=6,
)
ax.annotate(
    f"Critical Point\n({critical_T:.1f} K, {critical_P / 1e6:.2f} MPa)",
    xy=(critical_T, critical_P),
    xytext=(-65, 28),
    textcoords="offset points",
    fontsize=8,
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.0},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.85, "pad": 2, "boxstyle": "round,pad=0.3"},
    zorder=6,
)

# Phase region labels with path effects for readability over fills
ax.text(
    0.06,
    0.74,
    "SOLID",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="bold",
    color=IMPRINT_PALETTE[2],
    alpha=0.9,
    ha="center",
    path_effects=text_outline,
    zorder=4,
)
ax.text(
    0.39,
    0.74,
    "LIQUID",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="bold",
    color=IMPRINT_PALETTE[0],
    alpha=0.9,
    ha="center",
    path_effects=text_outline,
    zorder=4,
)
ax.text(
    0.6,
    0.09,
    "GAS",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="bold",
    color=IMPRINT_PALETTE[5],
    alpha=0.9,
    ha="center",
    path_effects=text_outline,
    zorder=4,
)
ax.text(
    0.87,
    0.9,
    "SUPERCRITICAL\nFLUID",
    transform=ax.transAxes,
    fontsize=8,
    fontweight="bold",
    color=IMPRINT_PALETTE[3],
    alpha=0.9,
    ha="center",
    path_effects=text_outline,
    zorder=4,
)

# Style
title = "phase-diagram-pt · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(PRESSURE, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
