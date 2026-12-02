"""anyplot.ai
scatter-basic: Basic Scatter Plot
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the brand green and the only series here
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

mpl.rcParams.update(
    {"font.family": "DejaVu Sans", "axes.titlepad": 18, "axes.labelpad": 12, "axes.unicode_minus": True}
)

# Columns: set these to your table's column names
HOURS = "Study Hours per Week"  # role: x
SCORE = "Exam Score (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
study_hours = np.random.uniform(1, 12, 180)
exam_scores = np.clip(38 + study_hours * 4.5 + np.random.normal(0, 12, 180), 35, 100)
df = pd.DataFrame({HOURS: study_hours, SCORE: exam_scores})

# Plot
title = "scatter-basic · python · matplotlib · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

ax.scatter(
    df[HOURS], df[SCORE], s=90, alpha=0.7, color=IMPRINT_PALETTE[0], edgecolors=PAGE_BG, linewidths=0.6, zorder=3
)

ax.set_xlabel(HOURS, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

ax.tick_params(axis="both", which="both", labelsize=8, colors=INK_SOFT, length=0, pad=8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
    ax.spines[spine].set_linewidth(0.8)

ax.grid(True, alpha=0.12, linewidth=0.6, color=INK)
ax.set_axisbelow(True)
ax.margins(x=0.04, y=0.08)

fig.subplots_adjust(left=0.09, right=0.97, top=0.90, bottom=0.14)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
