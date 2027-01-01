"""anyplot.ai
titration-curve: Acid-Base Titration Curve
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent this file from shadowing the installed matplotlib package on sys.path
_sd = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _sd]
del _sd

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# --- Theme ---
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
NEUTRAL_PH = 7.0  # pH of pure water at 25 °C, true for any titration

# Columns: set these to your table's column names
VOLUME = "Volume of NaOH added (mL)"  # role: volume_ml
PH = "pH"  # role: ph

# Data: replace this block with your own table, for example df = pd.read_csv("titration.csv")
# 25 mL of 0.1 M HCl titrated with 0.1 M NaOH
c_acid, v_acid, c_base = 0.1, 25.0, 0.1
volume_ml = np.linspace(0, 50, 1001)
moles_acid = c_acid * v_acid / 1000
moles_base = c_base * volume_ml / 1000
total_volume = (v_acid + volume_ml) / 1000
excess_acid = moles_acid - moles_base
excess_base = moles_base - moles_acid
with np.errstate(divide="ignore", invalid="ignore"):  # np.where evaluates both branches
    ph = np.where(
        excess_acid > 1e-10,
        -np.log10(excess_acid / total_volume),
        np.where(excess_base > 1e-10, 14.0 + np.log10(excess_base / total_volume), NEUTRAL_PH),
    )
df = pd.DataFrame({VOLUME: volume_ml, PH: ph})

# Plot: reads only df and the constants above
volume = df[VOLUME].to_numpy()
ph_values = df[PH].to_numpy()
dph_dv = np.gradient(ph_values, volume)
eq_idx = int(np.nanargmax(dph_dv))  # the equivalence point is the steepest point of the curve
eq_volume = float(volume[eq_idx])
eq_ph = float(ph_values[eq_idx])

dph_dv_display = np.clip(dph_dv, 0, None)

# --- Canvas: 3200×1800 px (landscape 16:9) ---
fig, ax1 = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax2 = ax1.twinx()
# The derivative axis sits behind and paints the page color; the pH axis is drawn in front of it
ax2.set_facecolor(PAGE_BG)
ax2.set_zorder(1)
ax1.set_zorder(2)
ax1.patch.set_visible(False)

ph_color = IMPRINT[0]  # #009E73 — Imprint position 1 (brand green)
dphdv_color = IMPRINT[1]  # #C475FD — Imprint position 2 (lavender)

# --- pH curve (primary) ---
ax1.plot(volume, ph_values, color=ph_color, linewidth=2.5, zorder=3, solid_capstyle="round")

# --- Derivative curve (secondary) ---
ax2.plot(volume, dph_dv_display, color=dphdv_color, linewidth=2.0, alpha=0.85, zorder=2)
peak_mask = np.abs(volume - eq_volume) <= 0.2 * eq_volume
ax2.fill_between(volume[peak_mask], 0, dph_dv_display[peak_mask], color=dphdv_color, alpha=0.15, zorder=1)

# --- Equivalence point — dashed vertical line (spec requirement) ---
ax1.axvline(x=eq_volume, color=INK_MUTED, linestyle="--", linewidth=0.9, alpha=0.5, zorder=2)
ax1.scatter([eq_volume], [eq_ph], color=IMPRINT[4], s=120, edgecolors="white", linewidth=1.5, zorder=5)
ax1.annotate(
    f"Equivalence Point\n{eq_volume:.0f} mL · pH {eq_ph:.0f}",
    xy=(eq_volume, eq_ph),
    xytext=(0.68, 0.25),
    textcoords="axes fraction",
    fontsize=8,
    fontweight="medium",
    color=INK,
    arrowprops={"arrowstyle": "-|>", "color": INK_SOFT, "lw": 1.2, "connectionstyle": "arc3,rad=-0.15"},
    bbox={
        "boxstyle": "round,pad=0.4",
        "facecolor": ELEVATED_BG,
        "edgecolor": IMPRINT[4],
        "alpha": 0.95,
        "linewidth": 1.0,
    },
    zorder=6,
)

# --- Buffer region shading (lighter alpha) ---
gradual_lo, gradual_hi = 0.08 * eq_volume, 0.8 * eq_volume
buf_mask = (volume >= gradual_lo) & (volume <= gradual_hi)
ax1.fill_between(volume[buf_mask], 0, ph_values[buf_mask], alpha=0.14, color=ph_color, zorder=1, linewidth=0)
ax1.text(
    (gradual_lo + gradual_hi) / 2,
    0.03,
    "Gradual pH Change Region",
    transform=ax1.get_xaxis_transform(),
    fontsize=8,
    color=INK_SOFT,
    ha="center",
    style="italic",
    bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.7},
)

# --- Steep rise annotation ---
ax1.annotate(
    "Steep rise\nnear equivalence",
    xy=(eq_volume, eq_ph - 1.5),
    xytext=(0.2, 0.72),
    textcoords="axes fraction",
    fontsize=8,
    color=INK_SOFT,
    ha="center",
    arrowprops={"arrowstyle": "->", "color": INK_MUTED, "lw": 1.0, "connectionstyle": "arc3,rad=0.3"},
    bbox={
        "boxstyle": "round,pad=0.25",
        "facecolor": ELEVATED_BG,
        "edgecolor": INK_SOFT,
        "alpha": 0.85,
        "linewidth": 0.7,
    },
)

# --- Neutral pH reference line ---
ax1.axhline(y=NEUTRAL_PH, color=INK_MUTED, linestyle="--", linewidth=0.6, alpha=0.35, zorder=1)
ax1.text(
    0.99,
    NEUTRAL_PH + 0.3,
    "pH 7",
    transform=ax1.get_yaxis_transform(),
    fontsize=8,
    color=INK_MUTED,
    ha="right",
    alpha=0.7,
)

# --- Primary axis styling ---
ax1.set_xlabel(VOLUME, fontsize=10, color=INK, labelpad=6)
ax1.set_ylabel(PH, fontsize=10, color=ph_color, labelpad=6)
ax1.set_ylim(0, 14)
ax1.set_xlim(np.nanmin(volume), np.nanmax(volume))
ax1.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax1.tick_params(axis="y", labelsize=8, colors=ph_color, labelcolor=ph_color)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.spines["left"].set_color(ph_color)
ax1.spines["bottom"].set_color(INK_SOFT)
ax1.yaxis.grid(True, alpha=0.12, linewidth=0.6, color=INK)
ax1.xaxis.set_minor_locator(ticker.AutoMinorLocator(2))
ax1.yaxis.set_minor_locator(ticker.AutoMinorLocator(2))
ax1.tick_params(which="minor", length=2, color=INK_MUTED)

# --- Secondary axis styling ---
ax2.set_ylim(0, np.nanmax(dph_dv_display) * 1.05)
ax2.set_ylabel("dpH/dV (rate of pH change)", fontsize=10, color=dphdv_color, labelpad=6)
ax2.tick_params(axis="y", labelsize=8, colors=dphdv_color, labelcolor=dphdv_color)
for side in ("top", "left", "bottom"):
    ax2.spines[side].set_visible(False)
ax2.spines["right"].set_color(dphdv_color)

# --- Legend ---
legend_elements = [
    Line2D([0], [0], color=ph_color, linewidth=2.5, label="pH curve"),
    Line2D([0], [0], color=dphdv_color, linewidth=2.0, label="dpH/dV"),
]
leg = ax1.legend(handles=legend_elements, fontsize=8, loc="upper left")
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# --- Title (fontsize scaled by length) ---
title = "HCl + NaOH Titration · titration-curve · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax1.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=10, color=INK)

fig.subplots_adjust(left=0.08, right=0.87, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
