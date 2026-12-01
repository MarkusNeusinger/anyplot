"""anyplot.ai
bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os
import pathlib
import sys


# Remove this script's directory from sys.path so `import matplotlib` resolves
# to the installed package, not this file (which shares the name).
_HERE = str(pathlib.Path(__file__).parent.resolve())
sys.path = [p for p in sys.path if p != _HERE]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Save outputs next to this script regardless of CWD
_OUT = pathlib.Path(__file__).parent

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic zone colors — fitness convention: grey / blue / green / ochre / red
# Imprint palette members chosen by semantic exception (each zone has a strong hue convention)
ZONE_COLORS = [INK_MUTED, "#4467A3", "#009E73", "#BD8233", "#AE3030"]

# Columns: set these to your table's column names
ZONE = "Zone"  # role: zone
ZONE_NAME = "Zone name"  # role: extra
MINUTES = "Time (minutes)"  # role: minutes
HR_LOW = "Lower bound (bpm)"  # role: hr_low
HR_HIGH = "Upper bound (bpm)"  # role: hr_high

# Data: replace this block with your own table, for example df = pd.read_csv("zones.csv") — 60-minute tempo run
df = pd.DataFrame(
    {
        ZONE: ["Z1", "Z2", "Z3", "Z4", "Z5"],
        ZONE_NAME: ["Recovery", "Endurance", "Aerobic", "Threshold", "Maximum"],
        MINUTES: [8, 22, 15, 12, 3],
        HR_LOW: [np.nan, 115, 138, 156, 169],
        HR_HIGH: [115, 138, 156, 169, np.nan],
    }
)


# Plot
def hr_text(low, high):
    if pd.isna(low):
        return f"< {high:g} bpm"
    if pd.isna(high):
        return f"> {low:g} bpm"
    return f"{low:g}–{high:g} bpm"


x = np.arange(len(df))
colors = [ZONE_COLORS[i] if i < len(ZONE_COLORS) else IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in x]
bar_labels = [f"{m:g} min" for m in df[MINUTES]]
tick_labels = [
    f"{zone}  {name}\n{hr_text(low, high)}"
    for zone, name, low, high in zip(df[ZONE], df[ZONE_NAME], df[HR_LOW], df[HR_HIGH], strict=True)
]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

bars = ax.bar(x, df[MINUTES], color=colors, width=0.55, zorder=2, edgecolor=PAGE_BG, linewidth=1.5)

# Emphasize the dominant bar (longest time in zone)
dominant_idx = int(df[MINUTES].to_numpy().argmax())
bars[dominant_idx].set_edgecolor(INK)
bars[dominant_idx].set_linewidth(2.0)
bars[dominant_idx].set_zorder(3)

# Idiomatic bar labels via ax.bar_label() (available since matplotlib 3.4)
ax.bar_label(bars, labels=bar_labels, fontsize=9, fontweight="bold", padding=4, color=INK)

# Style
title = "bar-heart-rate-zones · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=14)
ax.set_ylabel(MINUTES, fontsize=10, color=INK, labelpad=10)
ax.set_xlabel("Heart Rate Training Zone", fontsize=10, color=INK, labelpad=14)

ax.set_xticks(x)
ax.tick_params(axis="both", which="both", length=0, labelsize=9, labelcolor=INK_SOFT)
ax.set_xticklabels(tick_labels, fontsize=9, color=INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.set_xlim(-0.6, len(df) - 0.4)
ax.set_ylim(0, df[MINUTES].max() * 1.22)

# Total training time — anchors the workout narrative
ax.text(
    0.98,
    0.97,
    f"Total: {df[MINUTES].sum():g} min",
    ha="right",
    va="top",
    transform=ax.transAxes,
    fontsize=9,
    fontweight="medium",
    color=INK_SOFT,
)

fig.subplots_adjust(left=0.12, right=0.97, top=0.88, bottom=0.24)

# Save
plt.savefig(_OUT / f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
