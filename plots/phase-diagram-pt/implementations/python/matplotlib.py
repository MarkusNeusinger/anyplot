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

# Constants
SOLID_LIQUID = "solid-liquid"  # the three boundary types of any P-T phase diagram
LIQUID_GAS = "liquid-gas"
SOLID_GAS = "solid-gas"

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase boundary"  # role: phase_boundary

# Data: replace this block with your own table, for example df = pd.read_csv("boundaries.csv")
# Water: triple point 273.16 K / 611.73 Pa, critical point 647.1 K / 22.064 MPa
_triple_T, _triple_P, _critical_T, _critical_P = 273.16, 611.73, 647.1, 22.064e6
_R = 8.314  # J/(mol·K)
_L_sub = 51059  # J/mol, sublimation enthalpy (Clausius-Clapeyron)
# Vaporization enthalpy fitted so the curve ends exactly on the critical point
_L_vap = _R * np.log(_critical_P / _triple_P) / (1 / _triple_T - 1 / _critical_T)

_T_sg = np.linspace(200, _triple_T, 80)
_T_lg = np.linspace(_triple_T, _critical_T, 100)
_T_sl = np.linspace(_triple_T, 240, 100)  # water's melting curve leans toward lower temperature
df = pd.concat(
    [
        pd.DataFrame(
            {
                TEMPERATURE: _T_sg,
                PRESSURE: _triple_P * np.exp((_L_sub / _R) * (1 / _triple_T - 1 / _T_sg)),
                BOUNDARY: SOLID_GAS,
            }
        ),
        pd.DataFrame(
            {
                TEMPERATURE: _T_lg,
                PRESSURE: _triple_P * np.exp((_L_vap / _R) * (1 / _triple_T - 1 / _T_lg)),
                BOUNDARY: LIQUID_GAS,
            }
        ),
        pd.DataFrame(
            {TEMPERATURE: _T_sl, PRESSURE: _triple_P + (_T_sl - _triple_T) * (-1.4e7), BOUNDARY: SOLID_LIQUID}
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
clean = df.dropna(subset=[TEMPERATURE, PRESSURE])
groups = [rows.sort_values(TEMPERATURE) for _, rows in clean.groupby(BOUNDARY, sort=False)]
# The liquid-gas curve reaches the highest temperature (the critical point); of the rest, the
# sublimation curve starts coldest and the melting curve is the other one
lg = max(groups, key=lambda g: g[TEMPERATURE].max())
rest = sorted((g for g in groups if g is not lg), key=lambda g: g[TEMPERATURE].min())
sg = rest[0] if rest else lg.iloc[:1]
sl = rest[-1] if len(rest) > 1 else lg.iloc[:1]
curves = [sg, lg, sl]
# Triple point: where the liquid-gas curve starts; critical point: where it ends
triple_T, triple_P = lg[TEMPERATURE].iloc[0], lg[PRESSURE].iloc[0]
critical_T, critical_P = lg[TEMPERATURE].iloc[-1], lg[PRESSURE].iloc[-1]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.set_yscale("log")
x_min, x_max = clean[TEMPERATURE].min() * 0.9, critical_T * 1.24
y_min, y_max = 10 ** np.floor(np.log10(triple_P) - 1), clean[PRESSURE].max() * 1.08
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)

# Phase region fills — Imprint palette at low alpha, semantic color mapping
# gas → cyan (atmosphere), liquid → green (water/life), solid → blue (ice), supercritical → ochre (heat)
gas_T = np.concatenate([sg[TEMPERATURE], lg[TEMPERATURE]])
gas_P = np.concatenate([sg[PRESSURE], lg[PRESSURE]])
ax.fill_between(gas_T, y_min, gas_P, color=IMPRINT_PALETTE[5], alpha=0.20, zorder=1)

# Liquid: from the triple point along the vaporization curve, over the top, back down the melting curve
liquid_T = np.concatenate([lg[TEMPERATURE], [critical_T, sl[TEMPERATURE].iloc[0]], sl[TEMPERATURE]])
liquid_P = np.concatenate([lg[PRESSURE], [y_max, y_max], sl[PRESSURE]])
ax.fill(liquid_T, liquid_P, color=IMPRINT_PALETTE[0], alpha=0.20, zorder=1)

# Solid: sublimation curve, then up the melting curve to the top edge, back along the top and down the left edge
solid_T = np.concatenate([[x_min], sg[TEMPERATURE], sl[TEMPERATURE][::-1], [sl[TEMPERATURE].iloc[0], x_min]])
solid_P = np.concatenate([[sg[PRESSURE].iloc[0]], sg[PRESSURE], sl[PRESSURE][::-1], [y_max, y_max]])
ax.fill(solid_T, solid_P, color=IMPRINT_PALETTE[2], alpha=0.20, zorder=1)

ax.fill_between([critical_T, x_max], critical_P, y_max, color=IMPRINT_PALETTE[3], alpha=0.20, zorder=1)

# Dashed reference lines at the critical point
ax.axhline(critical_P, color=INK_MUTED, linewidth=0.8, linestyle=(0, (5, 5)), alpha=0.4, zorder=2)
ax.axvline(critical_T, color=INK_MUTED, linewidth=0.8, linestyle=(0, (5, 5)), alpha=0.4, zorder=2)

# Phase boundary curves — all Imprint brand green (single boundary type)
text_outline = [pe.withStroke(linewidth=3, foreground=PAGE_BG)]
curve_color = IMPRINT_PALETTE[0]  # #009E73
for curve in curves:
    ax.plot(curve[TEMPERATURE], curve[PRESSURE], color=curve_color, linewidth=2.5, zorder=3)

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
    fontsize=7.5,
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
    fontsize=7.5,
    color=INK,
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.0},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.85, "pad": 2, "boxstyle": "round,pad=0.3"},
    zorder=6,
)

# Phase region labels with path effects for readability over fills, placed from the diagram's own key points
log_span = np.log10(y_max) - np.log10(triple_P)
upper_P = 10 ** (np.log10(triple_P) + 0.7 * log_span)
region_labels = [
    ("SOLID", x_min + (triple_T - x_min) * 0.38, upper_P, IMPRINT_PALETTE[2], 9),
    ("LIQUID", triple_T + (critical_T - triple_T) * 0.4, upper_P, IMPRINT_PALETTE[0], 9),
    ("GAS", critical_T * 0.85, y_min * 5, IMPRINT_PALETTE[5], 9),
    ("SUPERCRITICAL\nFLUID", (critical_T + x_max) / 2, np.sqrt(critical_P * y_max), IMPRINT_PALETTE[3], 8),
]
for label, x, y, color, size in region_labels:
    ax.text(
        x,
        y,
        label,
        fontsize=size,
        fontweight="bold",
        color=color,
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
