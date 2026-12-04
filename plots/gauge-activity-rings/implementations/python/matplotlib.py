"""anyplot.ai
gauge-activity-rings: Activity Rings Progress Chart
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Created: 2026-06-14
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle, Wedge


# Theme tokens (Imprint palette + chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
METRIC = "Metric"  # role: metric
VALUE = "Value"  # role: value
GOAL = "Goal"  # role: goal
UNIT = "Unit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
df = pd.DataFrame(
    {METRIC: ["Move", "Exercise", "Stand"], VALUE: [420, 28, 9], GOAL: [600, 30, 12], UNIT: ["kcal", "min", "hr"]}
)

# Plot: reads only df and the constants above
RING_WIDTH = 0.115  # ring thickness in data units
RING_PITCH = 0.25  # distance between ring centres, outer → inner
OUTER_RADIUS = 0.78  # mid-radius of the outermost ring

fractions = (df[VALUE] / df[GOAL]).clip(upper=1.0).to_numpy()
avg_pct = np.nanmean(fractions)
pitch = min(RING_PITCH, (OUTER_RADIUS - RING_WIDTH) / max(len(df) - 1, 1))  # shrinks for many rings
radii = OUTER_RADIUS - pitch * np.arange(len(df))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")
ax.set_xlim(-1.1, 1.1)
ax.set_ylim(-1.1, 1.1)
ax.axis("off")

for i, (r, frac) in enumerate(zip(radii, fractions, strict=False)):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    outer_r = r + RING_WIDTH / 2

    # Background track — full Wedge ring at low opacity
    ax.add_patch(
        Wedge((0, 0), outer_r, 0, 360, width=RING_WIDTH, facecolor=color, edgecolor="none", alpha=0.15, zorder=2)
    )

    if frac > 0:
        # Progress arc — Wedge sweeping clockwise from 90° (12 o'clock)
        # Wedge uses CCW angles from positive x-axis; clockwise sweep maps to theta2=90, theta1=90-frac*360
        theta1_deg = 90 - frac * 360
        ax.add_patch(
            Wedge((0, 0), outer_r, theta1_deg, 90, width=RING_WIDTH, facecolor=color, edgecolor="none", zorder=3)
        )

        # Rounded caps — a disc at each endpoint of the progress arc
        cap_r = RING_WIDTH / 2
        ax.add_patch(Circle((0.0, r), cap_r, facecolor=color, edgecolor="none", zorder=4))
        theta_end = np.radians(theta1_deg)
        ax.add_patch(
            Circle((r * np.cos(theta_end), r * np.sin(theta_end)), cap_r, facecolor=color, edgecolor="none", zorder=4)
        )

# Center summary — overall average progress
ax.text(0, 0.06, f"{avg_pct:.0%}", ha="center", va="center", fontsize=22, fontweight="bold", color=INK, zorder=5)
ax.text(0, -0.10, "Daily Goals", ha="center", va="center", fontsize=9, color=INK_MUTED, zorder=5)

# Title
title = "gauge-activity-rings · python · matplotlib · anyplot.ai"
n = len(title)
title_fs = max(8, round(12 * 67 / n)) if n > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK, pad=14)

# Per-ring metric labels below the chart (figure coordinates)
fig.subplots_adjust(left=0.05, right=0.95, top=0.93, bottom=0.12)

for i, (row, frac) in enumerate(zip(df.itertuples(index=False), fractions, strict=False)):
    metric, value, goal, unit = row
    label = f"●  {metric}     {value:g} / {goal:g} {unit}     ({frac:.0%})"
    fig.text(
        0.50,
        0.160 - 0.033 * i,
        label,
        ha="center",
        va="top",
        fontsize=10,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
