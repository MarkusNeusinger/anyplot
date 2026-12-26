""" anyplot.ai
radar-basic: Basic Radar Chart
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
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
RING_COUNT = 5  # about five rings, whatever the scale
LABEL_ANGLE = 6.78 * 360 / 7  # degrees: between the last spoke and the first, where both outlines clear the rings

CATEGORY = "Attribute"  # role: category
VALUES = ["55% cocoa", "85% cocoa"]  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Cocoa", "Bitter", "Astringent", "Sour", "Sweet", "Vanilla", "Melting"],
        VALUES[0]: [5.0, 3.1, 1.4, 1.6, 6.4, 4.3, 7.1],  # sweeter, softer, milder
        VALUES[1]: [8.2, 7.8, 4.6, 3.2, 1.7, 0.9, 4.8],  # intense, bitter, little sweetness
    }
)

# Plot
labels = list(df[CATEGORY])
angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False)
angles_closed = np.append(angles, angles[0])
# Ring step: the smallest 1-2-2.5-5 step that gives at most RING_COUNT rings over the data
raw_step = df[VALUES].max().max() / RING_COUNT
decade = 10 ** np.floor(np.log10(raw_step))
GRID_STEP = next(m * decade for m in (1, 2, 2.5, 5, 10) if m * decade >= raw_step - 1e-9)
grid_max = np.ceil(df[VALUES].max().max() / GRID_STEP - 1e-9) * GRID_STEP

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

# Axis configuration: the last ring is the outer edge, attribute names stand outside it
ax.set_xticks(angles)
ax.set_xticklabels(labels, fontsize=11, color=INK)
ax.tick_params(axis="x", pad=14)

ax.set_ylim(0, grid_max)
ticks = np.arange(GRID_STEP, grid_max + GRID_STEP / 2, GRID_STEP)
ax.set_yticks(ticks)
ax.set_rlabel_position(LABEL_ANGLE)
ax.set_yticklabels([])
for t in ticks:  # ring values, drawn above the data; the outer one sits just inside its circle
    outer = t == ticks[-1]
    ax.text(
        np.radians(LABEL_ANGLE),
        t - 0.03 * grid_max if outer else t,
        f"{t:g}",
        fontsize=11,
        color=INK_SOFT,
        ha="center",
        va="top" if outer else "center",
        zorder=6,
    )

# Grid and outer spine
ax.grid(True, alpha=0.18, linewidth=1.0, color=INK)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(0.8)

# Title and subtitle
title = "radar-basic · python · matplotlib · anyplot.ai"
fig.text(0.5, 0.965, title, fontsize=14, fontweight="medium", ha="center", va="center", color=INK)
subtitle = f"Taste of two dark chocolates, mean panel intensity from 0 to {grid_max:g}"
fig.text(0.5, 0.925, subtitle, ha="center", va="center", fontsize=11, color=INK_SOFT)

# Legend
leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), fontsize=12, ncol=len(VALUES))
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.15, right=0.85, top=0.83, bottom=0.16)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
