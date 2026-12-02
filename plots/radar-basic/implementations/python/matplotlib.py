"""anyplot.ai
radar-basic: Basic Radar Chart
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GRID_STEP = 20  # radial gridline interval
LABEL_ROOM = 1.18  # radial extent beyond the outer ring, so axis labels clear the data

CATEGORY = "Competency"  # role: category
VALUES = ["Senior Developer", "Team Lead"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Communication", "Technical Skills", "Teamwork", "Problem Solving", "Leadership", "Creativity"],
        VALUES[0]: [82, 94, 75, 90, 48, 78],  # strong technical, weaker leadership
        VALUES[1]: [88, 55, 96, 62, 91, 70],  # strong people skills, weaker technical
    }
)

# Plot
labels = list(df[CATEGORY])
angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False)
angles_closed = np.append(angles, angles[0])
grid_max = int(np.ceil(df[VALUES].max().max() / GRID_STEP) * GRID_STEP)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"polar": True}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Start from top (12 o'clock), go clockwise
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)

for i, role in enumerate(VALUES):
    values = np.append(df[role].to_numpy(), df[role].iloc[0])
    ax.fill(angles_closed, values, color=IMPRINT_PALETTE[i], alpha=0.25, zorder=2)
    ax.plot(
        angles_closed,
        values,
        color=IMPRINT_PALETTE[i],
        linewidth=3,
        marker="o",
        markersize=10,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.5,
        label=role,
        zorder=3,
    )

# Axis configuration
ax.set_xticks(angles)
ax.set_xticklabels(labels, fontsize=18, color=INK)

# Extend past the outer ring so category labels clear the data; gridlines stay at the regular intervals
ax.set_ylim(0, grid_max * LABEL_ROOM)
ticks = np.arange(GRID_STEP, grid_max + 1, GRID_STEP)
ax.set_yticks(ticks)
ax.set_rlabel_position(22.5)
ax.set_yticklabels([str(t) for t in ticks], fontsize=16, color=INK_MUTED)

# Grid and outer spine
ax.grid(True, alpha=0.18, linewidth=1.0, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(0.8)

# Title
title = "Employee Performance · radar-basic · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 60 / len(title)))  # radar axes are narrower than the canvas, so scale tighter
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", pad=28, color=INK)

# Legend
leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), fontsize=16, ncol=len(VALUES))
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.12, right=0.84, top=0.88, bottom=0.16)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
