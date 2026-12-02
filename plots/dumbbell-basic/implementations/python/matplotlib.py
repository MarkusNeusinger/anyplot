""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Created: 2026-12-02
"""

import os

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

# Imprint palette — start dots take position 1, end dots position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
DEPARTMENT = "Department"  # role: category
BEFORE = "Before"  # role: start_value
AFTER = "After"  # role: end_value
SCORE_LABEL = "Satisfaction Score (0–100)"

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering", "Marketing", "Sales", "HR", "Finance", "Operations", "Customer Support", "Product"],
        BEFORE: [65, 58, 72, 45, 68, 52, 40, 75],
        AFTER: [82, 71, 78, 73, 75, 68, 62, 88],
    }
)

# Plot: reads only df and the constants above
df = df.assign(change=df[AFTER] - df[BEFORE]).sort_values("change", kind="stable").reset_index(drop=True)
y = np.arange(len(df))

# Canonical 3200 × 1800 px landscape canvas — figsize=(8,4.5), dpi=400
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Thin, subtle connecting lines from start to end value
ax.hlines(y, df[BEFORE], df[AFTER], color=INK_SOFT, linewidth=1.0, alpha=0.5, zorder=1)

# Dots; edgecolors=PAGE_BG gives theme-adaptive halos
ax.scatter(df[BEFORE], y, s=120, color=IMPRINT_PALETTE[0], zorder=3, edgecolors=PAGE_BG, linewidths=1.5, label=BEFORE)
ax.scatter(df[AFTER], y, s=120, color=IMPRINT_PALETTE[1], zorder=3, edgecolors=PAGE_BG, linewidths=1.5, label=AFTER)

# Difference labels on the largest and the smallest change
for i in (0, len(df) - 1):
    ax.annotate(
        f"{df['change'][i]:+.0f} pts",
        xy=(np.fmax(df[BEFORE][i], df[AFTER][i]), i),
        xytext=(8, 0),
        textcoords="offset points",
        fontsize=8,
        color=INK_MUTED,
        va="center",
    )

# Axes
ax.set_yticks(y, df[DEPARTMENT])
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
low = df[[BEFORE, AFTER]].min().min()
high = df[[BEFORE, AFTER]].max().max()
ax.set_xlim(low - 0.25 * (high - low), high + 0.4 * (high - low))

title = "dumbbell-basic · python · matplotlib · anyplot.ai"
title_fs = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fs, fontweight="medium", color=INK)
ax.set_xlabel(SCORE_LABEL, fontsize=10, color=INK)
ax.set_ylabel(DEPARTMENT, fontsize=10, color=INK)

# Spines: L-shaped (top + right removed)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# Subtle x-axis grid
ax.xaxis.grid(True, color=INK, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)

leg = ax.legend(fontsize=8, loc="lower right", frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_frame().set_linewidth(0.8)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Explicit margins — do NOT use bbox_inches='tight' on savefig (shrinks canvas)
fig.subplots_adjust(left=0.19, right=0.95, top=0.92, bottom=0.13)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
