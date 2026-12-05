""" anyplot.ai
donut-basic: Basic Donut Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-05
"""

import os
import sys


# matplotlib.py in this directory (sibling impl) shadows the real package — remove it from path.
_dir = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.normpath(p or ".") != os.path.normpath(_dir)]

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme — apply Imprint palette and background tokens via seaborn; set_context scales text proportionally
sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})
sns.set_context("notebook", font_scale=0.85)

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Departmental budget allocation (ordered largest → smallest for readability)
df = pd.DataFrame(
    {
        DEPARTMENT: ["Engineering", "Sales", "Operations", "Marketing", "R&D", "HR"],
        BUDGET: [520_000, 310_000, 240_000, 150_000, 95_000, 45_000],
    }
)

# Plot: reads only df and the constants above
total = df[BUDGET].sum()
share = df[BUDGET] / total * 100
wedge_colors = sns.color_palette(IMPRINT_PALETTE, n_colors=len(df)).as_hex()

# Square canvas 2400×2400 (figsize=(6, 6) @ dpi=400)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

wedges, _ = ax.pie(
    df[BUDGET],
    colors=wedge_colors,
    startangle=90,
    counterclock=False,
    wedgeprops={"width": 0.38, "edgecolor": PAGE_BG, "linewidth": 2},
)

# Center card — subtle filled circle contains the metric and provides visual elevation
center_circle = mpatches.Circle((0, 0), radius=0.52, facecolor=ELEVATED_BG, edgecolor=INK_SOFT, linewidth=0.5, zorder=2)
ax.add_patch(center_circle)

# External labels — staggered radii prevent crowding for small segments
for wedge, dept, pct in zip(wedges, df[DEPARTMENT], share, strict=True):
    angle = (wedge.theta2 + wedge.theta1) / 2
    angle_rad = np.deg2rad(angle)
    cos_a, sin_a = np.cos(angle_rad), np.sin(angle_rad)
    ha = "left" if cos_a >= 0 else "right"

    # Smaller shares sit further out with smaller text; slivers get a leader line
    radius, fontsize = (1.42, 8) if pct < 5 else (1.28, 9) if pct < 10 else (1.16, 10)
    x_text, y_text = radius * cos_a, radius * sin_a
    if pct < 5:
        ax.plot([1.03 * cos_a, x_text], [1.03 * sin_a, y_text], color=INK_SOFT, lw=0.8, solid_capstyle="round")
        x_text += 0.04 if cos_a >= 0 else -0.04
    ax.text(x_text, y_text, f"{dept}\n{pct:.1f}%", ha=ha, va="center", fontsize=fontsize, color=INK, linespacing=1.3)

# Center metric: label, separator and bold total (zorder=3 to appear above the circle)
ax.text(0, 0.18, "Total Budget", ha="center", va="center", fontsize=8, color=INK_SOFT, zorder=3)
ax.plot([-0.10, 0.10], [0.07, 0.07], color=INK_SOFT, linewidth=1.0, solid_capstyle="round", zorder=3)
ax.text(
    0,
    -0.08,
    f"${total / 1_000_000:.2f}M",
    ha="center",
    va="center",
    fontsize=20,
    fontweight="bold",
    color=INK,
    zorder=3,
)

# Title — descriptive prefix adds context; n>67 chars so fontsize scaled down
title = "FY2026 Budget Allocation · donut-basic · python · seaborn · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=16)

ax.set_aspect("equal")
ax.set_xlim(-1.42, 1.42)
ax.set_ylim(-1.42, 1.42)
sns.despine(ax=ax, top=True, bottom=True, left=True, right=True)
ax.set_axis_off()

fig.subplots_adjust(top=0.90, bottom=0.02, left=0.03, right=0.97)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
