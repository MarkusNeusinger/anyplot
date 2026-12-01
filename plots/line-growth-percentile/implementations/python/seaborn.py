"""anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MultipleLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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

# Constants
BOYS_BLUE = IMPRINT_PALETTE[2]  # clinical boys convention (semantic color exception)
ALERT_RED = IMPRINT_PALETTE[4]  # semantic: growth faltering / clinical alert
PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
MEASUREMENT = "Weight (kg)"  # role: measurement
PERCENTILE = "Percentile"  # role: extra
PATIENT_AGE = "Patient age (months)"  # role: patient_age
PATIENT_VALUE = "Patient weight (kg)"  # role: patient_value

# Data: replace this block with your own table, one row per age, the percentile columns and the visits
# WHO weight-for-age reference for boys, 0–36 months (realistic values)
z_scores = {"P3": -1.8808, "P10": -1.2816, "P25": -0.6745, "P50": 0.0, "P75": 0.6745, "P90": 1.2816, "P97": 1.8808}
who_ref_ages = np.array([0, 1, 2, 3, 4, 5, 6, 9, 12, 15, 18, 24, 30, 36])
who_ref_p50 = np.array([3.3, 4.5, 5.6, 6.4, 7.0, 7.5, 7.9, 9.2, 9.6, 10.3, 11.0, 12.2, 13.3, 14.3])
ages = np.arange(0, 37)
median_weight = np.interp(ages, who_ref_ages, who_ref_p50)
sd = 0.4 + 0.028 * ages

# Individual patient — boy drifting below P25 (growth faltering narrative)
patient_ages = np.array([0, 1, 2, 4, 6, 9, 12, 15, 18, 24, 30, 36])
patient_weights = np.array([3.5, 4.4, 5.4, 6.8, 7.6, 8.8, 9.1, 9.7, 10.2, 11.2, 12.0, 12.5])
visit = np.isin(ages, patient_ages)

df = pd.DataFrame({AGE: ages})
for label, z in z_scores.items():
    df[label] = median_weight + z * sd
df[PATIENT_AGE] = np.where(visit, ages, np.nan)
df[PATIENT_VALUE] = np.nan
df.loc[visit, PATIENT_VALUE] = patient_weights

# Plot: reads only df and the constants above
long_df = df.melt(id_vars=AGE, value_vars=PERCENTILES, var_name=PERCENTILE, value_name=MEASUREMENT)
patient_df = df.dropna(subset=[PATIENT_AGE, PATIENT_VALUE])
n_bands = len(PERCENTILES) - 1
mid = len(PERCENTILES) // 2

# Percentile line sizes: the median emphasized via thickness
line_sizes = {label: 2.5 if i == mid else 1.0 if abs(i - mid) == 1 else 0.8 for i, label in enumerate(PERCENTILES)}

# Band fills — graduated alpha (darker at the extremes), theme-adjusted for the dark background
band_base, band_step = (0.14, 0.08) if THEME == "light" else (0.20, 0.125)
band_alphas = [band_base + (abs(i - (n_bands - 1) / 2) - 0.5) * band_step for i in range(n_bands)]

# 3200 × 1800 px canvas (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Percentile bands (graduated fill between adjacent curves)
for i in range(n_bands):
    ax.fill_between(df[AGE], df[PERCENTILES[i]], df[PERCENTILES[i + 1]], color=BOYS_BLUE, alpha=band_alphas[i])

# Percentile lines — seaborn lineplot with hue and size encoding
sns.lineplot(
    data=long_df,
    x=AGE,
    y=MEASUREMENT,
    hue=PERCENTILE,
    hue_order=PERCENTILES,
    palette=dict.fromkeys(PERCENTILES, BOYS_BLUE),
    size=PERCENTILE,
    sizes=line_sizes,
    alpha=0.60,
    legend=False,
    ax=ax,
)
# Re-draw the median at full opacity for clinical emphasis
sns.lineplot(
    data=long_df[long_df[PERCENTILE] == PERCENTILES[mid]],
    x=AGE,
    y=MEASUREMENT,
    color=BOYS_BLUE,
    linewidth=2.5,
    alpha=1.0,
    legend=False,
    ax=ax,
)

# Patient trajectory — Imprint matte red (semantic: growth faltering alert)
sns.lineplot(data=patient_df, x=PATIENT_AGE, y=PATIENT_VALUE, color=ALERT_RED, linewidth=2.5, zorder=5, ax=ax)
sns.scatterplot(
    data=patient_df,
    x=PATIENT_AGE,
    y=PATIENT_VALUE,
    color=ALERT_RED,
    s=80,
    zorder=6,
    edgecolor=PAGE_BG,
    linewidth=1.5,
    legend=False,
    ax=ax,
)

# Percentile labels on the right margin, beside the end of each curve
for i, label in enumerate(PERCENTILES):
    ax.text(
        df[AGE].max() + 0.8,
        df[label].iloc[-1],
        label,
        fontsize=8,
        fontweight="bold" if i == mid else "normal",
        color=BOYS_BLUE if i == mid else INK_SOFT,
        va="center",
    )

# Axes and title
title = "line-growth-percentile · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", pad=10, color=INK)
ax.set_xlabel(AGE, fontsize=10, color=INK)
ax.set_ylabel(MEASUREMENT, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(df[AGE].min() - 0.5, df[AGE].max() + 4.0)
ax.xaxis.set_major_locator(MultipleLocator(3))
ax.xaxis.grid(False)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.set_ylim(0, None)

# Seaborn despine — idiomatic
sns.despine(ax=ax, top=True, right=True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
