""" anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: blue for the boys convention and red for the patient are semantic exceptions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
IMPRINT_BLUE = IMPRINT_PALETTE[2]  # clinical boys convention
IMPRINT_RED = IMPRINT_PALETTE[4]  # growth faltering alert

# Seaborn theme — theme-adaptive chrome
sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
        "font.family": "sans-serif",
    },
)

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_WEIGHT = "Patient weight (kg)"  # role: patient_value
PERCENTILE = "Percentile"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# WHO-style weight-for-age reference for boys, 0–36 months (synthetic, close to the published boys' standard):
# one smooth median formula (fast early gain that flattens steadily) and one log-scale spread formula
# whose skew term makes the curves wider above the median than below; the lower tail starts wider
ages = np.arange(0, 36.5, 0.5)
median = 3.30 + 1.70 * np.log1p(ages / 0.708) + 0.1186 * ages
z_scores = [-1.8808, -1.2816, -0.6745, 0.0, 0.6745, 1.2816, 1.8808]
df = pd.DataFrame({AGE: ages})
for label, z in zip(PERCENTILES, z_scores, strict=True):
    spread = 0.115 + (0.04 * np.exp(-ages / 2.5) if z < 0 else 0.0)  # lower tail is wider in the first months
    df[label] = median * np.exp(spread * z + 0.004 * z**2)
# Individual patient — boy drifting from the median toward P10 (growth faltering narrative)
visits = {0: 3.5, 1: 4.4, 2: 5.4, 4: 6.8, 6: 7.6, 9: 8.8, 12: 9.1, 15: 9.7, 18: 10.2, 24: 11.2, 30: 12.0, 36: 12.5}
df[PATIENT_WEIGHT] = df[AGE].map(visits)
df[PATIENT_AGE] = df[AGE].where(df[PATIENT_WEIGHT].notna())

# Plot: reads only df and the constants above
curves = df.set_index(AGE)[PERCENTILES]
ref = df.melt(id_vars=AGE, value_vars=PERCENTILES, var_name=PERCENTILE, value_name=WEIGHT)
pts = df[[PATIENT_AGE, PATIENT_WEIGHT]].dropna()
levels = PERCENTILES
median_level = levels[len(levels) // 2]
line_sizes = {
    lv: 2.5 if lv == median_level else (1.0 if abs(i - len(levels) // 2) == 1 else 0.8) for i, lv in enumerate(levels)
}

# Band fills: graduated alpha, darker at the extremes, stronger on the dark page
n_bands = len(levels) - 1
center = (n_bands - 1) / 2
lo_alpha, hi_alpha = (0.14, 0.30) if THEME == "light" else (0.20, 0.45)
band_alphas = [
    lo_alpha + (hi_alpha - lo_alpha) * (abs(i - center) - 0.5) / max(center - 0.5, 1) for i in range(n_bands)
]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Percentile bands (graduated fill between adjacent curves)
for i in range(n_bands):
    ax.fill_between(curves.index, curves[levels[i]], curves[levels[i + 1]], color=IMPRINT_BLUE, alpha=band_alphas[i])

# Percentile lines: seaborn lineplot with hue and size encoding
sns.lineplot(
    data=ref,
    x=AGE,
    y=WEIGHT,
    hue=PERCENTILE,
    hue_order=levels,
    palette=dict.fromkeys(levels, IMPRINT_BLUE),
    size=PERCENTILE,
    sizes=line_sizes,
    alpha=0.60,
    legend=False,
    ax=ax,
)
# Re-draw the median at full opacity for clinical emphasis
sns.lineplot(
    data=ref[ref[PERCENTILE] == median_level], x=AGE, y=WEIGHT, color=IMPRINT_BLUE, linewidth=2.5, legend=False, ax=ax
)

# Patient trajectory
sns.lineplot(data=pts, x=PATIENT_AGE, y=PATIENT_WEIGHT, color=IMPRINT_RED, linewidth=2.5, zorder=5, legend=False, ax=ax)
sns.scatterplot(
    data=pts,
    x=PATIENT_AGE,
    y=PATIENT_WEIGHT,
    color=IMPRINT_RED,
    s=80,
    zorder=6,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    legend=False,
    clip_on=False,
    ax=ax,
)

# Percentile labels on the right margin, each beside the end of its curve
age_max = df[AGE].max()
for level in levels:
    is_median = level == median_level
    ax.text(
        age_max + 0.8,
        curves[level].iloc[-1],
        level,
        fontsize=8,
        fontweight="bold" if is_median else "normal",
        color=IMPRINT_BLUE if is_median else INK_SOFT,
        va="center",
    )

# Axes and title
title = "line-growth-percentile · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=10, color=INK)
ax.set_xlabel(AGE, fontsize=10, color=INK)
ax.set_ylabel(WEIGHT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(df[AGE].min() - 0.5, age_max + 4)
ax.set_xticks(np.arange(df[AGE].min(), age_max + 1, 3))
ax.xaxis.grid(False)
w_min, w_max = df[[*PERCENTILES, PATIENT_WEIGHT]].min().min(), df[[*PERCENTILES, PATIENT_WEIGHT]].max().max()
ax.set_ylim(w_min - 0.05 * (w_max - w_min), w_max + 0.05 * (w_max - w_min))
# Horizontal grid drawn only up to the last age, so no line runs through the P3–P97 labels
ax.hlines(ax.get_yticks(), df[AGE].min(), age_max, color=INK, alpha=0.15, linewidth=0.6, zorder=0)
ax.yaxis.grid(False)

# Legend in the empty upper-left corner
patient_handle = Line2D(
    [], [], color=IMPRINT_RED, linewidth=2.5, marker="o", markersize=7, markeredgecolor=PAGE_BG, label="Patient (boy)"
)
ax.legend(handles=[patient_handle], loc="upper left", fontsize=9, frameon=True, framealpha=1.0)

# Seaborn despine — idiomatic
sns.despine(ax=ax, top=True, right=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
