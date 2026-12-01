""" anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the matplotlib package
_d = os.path.dirname(os.path.abspath(__file__))
while _d in sys.path:
    sys.path.remove(_d)

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per cohort in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TARGET = 20  # retention benchmark in percent, drawn as the dashed reference line

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
SIZE = "Cohort size"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
sample_cohorts = {
    "Jan 2025": {"size": 1245, "base_rate": 0.82, "plateau": 8},
    "Feb 2025": {"size": 1102, "base_rate": 0.80, "plateau": 12},
    "Mar 2025": {"size": 1380, "base_rate": 0.78, "plateau": 15},
    "Apr 2025": {"size": 1510, "base_rate": 0.85, "plateau": 22},
    "May 2025": {"size": 1423, "base_rate": 0.88, "plateau": 30},
}
rows = []
for name, info in sample_cohorts.items():
    rows.append({COHORT: name, SIZE: info["size"], WEEK: 0, RETENTION: 100.0})
    for week in range(1, 13):
        value = max(info["base_rate"] ** week * 100, info["plateau"]) + np.random.normal(0, 1.0)
        value = max(value, info["plateau"] - 2)
        rows.append({COHORT: name, SIZE: info["size"], WEEK: week, RETENTION: round(value, 1)})
df = pd.DataFrame(rows)

# Plot — landscape 3200×1800 (figsize=(8,4.5) × dpi=400)
title = "line-retention-cohort · python · matplotlib · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Graduated styling: older cohorts thinner and more transparent to emphasise recent ones,
# interpolated over the cohort rank so any number of cohorts is covered
groups = list(df.groupby(COHORT, sort=False))


def graded(i, values):
    return float(np.interp(i / max(len(groups) - 1, 1), np.linspace(0, 1, len(values)), values))


for i, (cohort, rows_c) in enumerate(groups):
    linewidth = graded(i, [2.0, 2.2, 2.5, 2.8, 3.2])
    ax.plot(
        rows_c[WEEK],
        rows_c[RETENTION],
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        linewidth=linewidth,
        alpha=graded(i, [0.60, 0.65, 0.75, 0.88, 1.0]),
        marker="o",
        markersize=graded(i, [5, 5.5, 6, 6.5, 7]),
        markeredgecolor=PAGE_BG,
        markeredgewidth=0.8,
        label=f"{cohort} (n={rows_c[SIZE].iloc[0]:,})",
        zorder=2 + i,
        path_effects=[pe.Stroke(linewidth=linewidth + 1.5, foreground=PAGE_BG), pe.Normal()],
    )

# Reference line at 20% retention benchmark
ax.axhline(y=TARGET, color=INK_MUTED, linestyle="--", linewidth=1.2, alpha=0.7, zorder=1)
ax.annotate(
    "20% retention target",
    xy=(df[WEEK].max(), TARGET),
    xytext=(df[WEEK].max() - 1.8, TARGET + 5),
    fontsize=8,
    color=INK_MUTED,
    fontstyle="italic",
    arrowprops={"arrowstyle": "-", "color": INK_MUTED, "lw": 0.8},
)

# Y-axis percentage formatter
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x)}%"))

# Style
ax.set_xlabel(WEEK, fontsize=10, color=INK)
ax.set_ylabel(RETENTION, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.set_xlim(df[WEEK].min() - 0.3, df[WEEK].max() + 0.5)
ax.set_ylim(0, 105)
ax.set_xticks(np.sort(df[WEEK].dropna().unique()))
ax.set_yticks([0, 20, 40, 60, 80, 100])

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

leg = ax.legend(fontsize=8, loc="upper right", framealpha=0.9, fancybox=False)
if leg:
    leg.get_frame().set_facecolor(ELEVATED_BG)
    leg.get_frame().set_edgecolor(INK_SOFT)
    plt.setp(leg.get_texts(), color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
