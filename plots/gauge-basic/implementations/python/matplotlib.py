""" anyplot.ai
gauge-basic: Basic Gauge Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os
import sys


# Script named matplotlib.py shadows the installed package when run from its own directory.
# Removing the first sys.path entry (the script's directory) before any matplotlib import
# restores the normal package lookup — the venv site-packages takes over.
sys.path.pop(0)

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint semantic anchors (red / amber / green traffic-light), low to high zone
ZONE_COLORS = ["#AE3030", "#DDCC77", "#009E73"]  # matte red = bad, amber = warning, brand green = good
ZONE_LABELS = ["Poor", "Fair", "Good"]
# Zone label ink: light on the red and green arcs, dark on the amber arc, in both themes
ZONE_LABEL_COLORS = ["#F0EFE8", "#1A1A17", "#F0EFE8"]
ANGLE_RANGE = 180  # semi-circular dial, left = minimum, right = maximum

# Columns: set these to your table's column names
VALUE = "Current Sales"  # role: value
MIN_VALUE = "Minimum"  # role: min_value
MAX_VALUE = "Maximum"  # role: max_value
THRESHOLDS = ["Threshold 1", "Threshold 2"]  # role: threshold_

# Data: replace this block with your own table, for example df = pd.read_csv("kpi.csv")
df = pd.DataFrame({VALUE: [72], MIN_VALUE: [0], MAX_VALUE: [100], THRESHOLDS[0]: [30], THRESHOLDS[1]: [70]})

# Plot: reads only df and the constants above
value = df[VALUE].iloc[0]
min_value = df[MIN_VALUE].iloc[0]
max_value = df[MAX_VALUE].iloc[0]
thresholds = np.unique(df[THRESHOLDS].iloc[0].dropna().to_numpy())  # one column per threshold, sorted
span = max_value - min_value
value_normalized = (value - min_value) / span
needle_angle = ANGLE_RANGE - value_normalized * ANGLE_RANGE

# Square canvas (2400×2400) for optimal gauge proportions
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Color zones with labels
zone_boundaries = [min_value, *thresholds, max_value]
zone_index = int(np.searchsorted(thresholds, value, side="right"))

for i in range(len(zone_boundaries) - 1):
    start_norm = (zone_boundaries[i] - min_value) / span
    end_norm = (zone_boundaries[i + 1] - min_value) / span
    wedge = mpatches.Wedge(
        center=(0, 0),
        r=1.0,
        theta1=ANGLE_RANGE - end_norm * ANGLE_RANGE,
        theta2=ANGLE_RANGE - start_norm * ANGLE_RANGE,
        width=0.3,
        facecolor=ZONE_COLORS[i % len(ZONE_COLORS)],
        edgecolor=PAGE_BG,
        linewidth=2,
    )
    ax.add_patch(wedge)

    # Zone label at arc midpoint (tangential orientation)
    mid_norm = (start_norm + end_norm) / 2
    mid_angle = ANGLE_RANGE - mid_norm * ANGLE_RANGE
    mid_rad = np.radians(mid_angle)
    ax.text(
        0.85 * np.cos(mid_rad),
        0.85 * np.sin(mid_rad),
        ZONE_LABELS[i % len(ZONE_LABELS)],
        ha="center",
        va="center",
        fontsize=8,
        fontweight="bold",
        color=ZONE_LABEL_COLORS[i % len(ZONE_LABEL_COLORS)],
        rotation=mid_angle - 90,
    )

# Inner fill (matches page background, cleans dial center)
ax.add_patch(mpatches.Wedge(center=(0, 0), r=0.65, theta1=0, theta2=180, facecolor=PAGE_BG, edgecolor="none"))

# Tick marks: minor every 5 % of the span, major every 25 %
major_ticks = np.linspace(min_value, max_value, 5)
minor_ticks = [t for t in np.linspace(min_value, max_value, 21) if not np.isclose(major_ticks, t).any()]

for tick in minor_ticks:
    tick_rad = np.radians(ANGLE_RANGE - (tick - min_value) / span * ANGLE_RANGE)
    ax.plot(
        [1.02 * np.cos(tick_rad), 1.05 * np.cos(tick_rad)],
        [1.02 * np.sin(tick_rad), 1.05 * np.sin(tick_rad)],
        color=INK_SOFT,
        linewidth=1.5,
    )

for tick in major_ticks:
    tick_rad = np.radians(ANGLE_RANGE - (tick - min_value) / span * ANGLE_RANGE)
    ax.plot(
        [1.02 * np.cos(tick_rad), 1.09 * np.cos(tick_rad)],
        [1.02 * np.sin(tick_rad), 1.09 * np.sin(tick_rad)],
        color=INK,
        linewidth=3,
    )
    # End labels sit beside their tick (anchored on the outer side) instead of over it
    end_side = np.sign(np.round(np.cos(tick_rad)))
    label_r = 1.13 if end_side else 1.19
    ax.text(
        label_r * np.cos(tick_rad),
        label_r * np.sin(tick_rad),
        f"{tick:g}",
        ha={-1.0: "right", 0.0: "center", 1.0: "left"}[end_side],
        va="center",
        fontsize=16,
        fontweight="bold",
        color=INK_SOFT,
    )

# Needle
needle_rad = np.radians(needle_angle)
ax.plot(
    [0, 0.78 * np.cos(needle_rad)],
    [0, 0.78 * np.sin(needle_rad)],
    color=INK,
    linewidth=5,
    solid_capstyle="round",
    zorder=9,
)

# Center cap (two-tone for definition)
ax.add_patch(plt.Circle((0, 0), 0.09, facecolor=INK, edgecolor="none", zorder=10))
ax.add_patch(plt.Circle((0, 0), 0.035, facecolor=PAGE_BG, edgecolor="none", zorder=11))

# Value label (in the color of the zone the value falls in) and context
ax.text(
    0,
    -0.36,
    f"{value:g}",
    ha="center",
    va="center",
    fontsize=56,
    fontweight="bold",
    color=ZONE_COLORS[zone_index % len(ZONE_COLORS)],
)
ax.text(0, -0.6, VALUE, ha="center", va="center", fontsize=18, color=INK_MUTED)

# Title
title = "gauge-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=20)

# Frame — square axes to match square canvas
ax.set_aspect("equal")
ax.set_xlim(-1.4, 1.4)
ax.set_ylim(-0.8, 1.3)
ax.axis("off")

fig.subplots_adjust(left=0.03, right=0.97, top=0.92, bottom=0.03)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
