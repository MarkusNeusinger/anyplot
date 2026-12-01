""" anyplot.ai
pyramid-basic: Basic Pyramid Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order (gender is abstract here: brand green, lavender)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
AGE_GROUP = "Age group"  # role: category
MALE_COL = "Male"  # role: value_left
FEMALE_COL = "Female"  # role: value_right
POPULATION = "Population (millions)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("pyramid.csv")
df = pd.DataFrame(
    {
        AGE_GROUP: ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"],
        MALE_COL: [4.8, 5.2, 6.1, 7.3, 8.5, 7.8, 5.9, 3.2, 1.2],
        FEMALE_COL: [4.5, 5.0, 6.3, 7.5, 8.7, 8.2, 6.4, 4.1, 2.1],
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

y_pos = np.arange(len(df))
bar_height = 0.78

# Male extends left (negative), female extends right (positive)
ax.barh(
    y_pos, -df[MALE_COL], height=bar_height, color=IMPRINT_PALETTE[0], label=MALE_COL, edgecolor=PAGE_BG, linewidth=0.6
)
ax.barh(
    y_pos,
    df[FEMALE_COL],
    height=bar_height,
    color=IMPRINT_PALETTE[1],
    label=FEMALE_COL,
    edgecolor=PAGE_BG,
    linewidth=0.6,
)

# Symmetric axis for fair comparison; tick labels show magnitudes on both sides
max_val = max(df[MALE_COL].max(), df[FEMALE_COL].max())
ax.set_xlim(-max_val * 1.08, max_val * 1.08)
ax.set_ylim(-0.7, len(df) - 0.3)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):g}"))

ax.set_yticks(y_pos)
ax.set_yticklabels(df[AGE_GROUP])

title = "pyramid-basic · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(POPULATION, fontsize=10, color=INK)
ax.set_ylabel(AGE_GROUP, fontsize=10, color=INK)
ax.tick_params(axis="both", colors=INK_SOFT, labelsize=9, length=0)

# Central divider — structural reference line in neutral ink
ax.axvline(x=0, color=INK_SOFT, linewidth=1.0)

# Subtle x-grid only, behind the bars
ax.set_axisbelow(True)
ax.xaxis.grid(True, alpha=0.15, color=INK, linewidth=0.8)

# Spines — keep only the bottom (L-shaped frame; left replaced by center line)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

# Legend — theme-adaptive elevated frame
leg = ax.legend(fontsize=8, loc="upper right", frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.095, right=0.97, top=0.9, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
