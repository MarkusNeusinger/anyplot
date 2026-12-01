""" anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os
import sys


sys.path.pop(0)  # prevent this file from shadowing the installed matplotlib package

import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ANYPLOT_AMBER = "#DDCC77"  # warning / caution semantic anchor

# Imprint sequential ramp for fields (colored cells that fill the plot), low → high retention
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
COHORT = "Signup Cohort"  # role: cohort
PERIOD = "Months Since Signup"  # role: period
RETENTION = "Retention Rate (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)
cohort_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]
cohort_sizes = [1200, 1350, 980, 1100, 1450, 1280, 1050, 1320, 1180, 1400]
decay_profiles = [1.0, 1.15, 1.3, 1.1, 0.55, 0.65, 1.2, 0.85, 1.05, 0.75]
rows = []
for i, (label, size) in enumerate(zip(cohort_labels, cohort_sizes, strict=True)):
    rate = 100.0
    rows.append((f"{label} 2024", 0, rate, size))
    for j in range(1, len(cohort_labels) - i):
        base_drop = (15 * np.exp(-0.25 * j) + 1.5) * decay_profiles[i]
        rate = max(rate - base_drop - np.random.uniform(-2, 2), 5)
        rows.append((f"{label} 2024", j, rate, size))
df = pd.DataFrame(rows, columns=[COHORT, PERIOD, RETENTION, COHORT_SIZE])

# Plot: reads only df and the constants above
table = df.pivot_table(index=COHORT, columns=PERIOD, values=RETENTION, sort=False)
sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
n_cohorts, n_periods = table.shape
retention = table.to_numpy()

# Best cohort: highest average retention after signup, among cohorts with at least 4 periods
observed = np.sum(~np.isnan(retention), axis=1)
avg_retention = np.array([np.nanmean(retention[i, 1:]) if observed[i] >= 4 else -np.inf for i in range(n_cohorts)])
best_cohort = int(np.argmax(avg_retention))

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

norm = mcolors.Normalize(vmin=0, vmax=100)

# Heatmap cells as rounded patches; missing positions stay empty
for i in range(n_cohorts):
    for j in range(n_periods):
        val = retention[i, j]
        if np.isnan(val):
            continue
        color = imprint_seq(norm(val))
        ax.add_patch(
            mpatches.FancyBboxPatch(
                (j - 0.47, i - 0.47),
                0.94,
                0.94,
                boxstyle=mpatches.BoxStyle.Round(pad=0, rounding_size=0.08),
                facecolor=color,
                edgecolor=PAGE_BG,
                linewidth=2.0,
            )
        )
        # Adaptive text: light on dark cells, dark on light cells
        luminance = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
        ax.text(
            j,
            i,
            f"{val:.0f}%",
            ha="center",
            va="center",
            fontsize=8 if val < 99.5 else 6.8,  # three-digit labels stay inside their cell
            fontweight="bold" if i == best_cohort else "medium",
            color="#FAF8F1" if luminance < 0.33 else "#1A1A17",
        )

# Highlight the best cohort row with an amber dashed border
ax.add_patch(
    mpatches.FancyBboxPatch(
        (-0.55, best_cohort - 0.55),
        observed[best_cohort] + 0.1,
        1.1,
        boxstyle=mpatches.BoxStyle.Round(pad=0, rounding_size=0.12),
        facecolor="none",
        edgecolor=ANYPLOT_AMBER,
        linewidth=2.5,
        linestyle="--",
        zorder=5,
    )
)

# Style
ax.set_xlim(-0.5, n_periods - 0.5)
ax.set_ylim(n_cohorts - 0.5, -0.5)
ax.set_xticks(range(n_periods))
ax.set_xticklabels([f"Month {p}" for p in table.columns], fontsize=8, color=INK_SOFT, rotation=45, ha="right")
ax.set_yticks(range(n_cohorts))
ytick_labels = [
    f"{'★ ' if idx == best_cohort else ''}{label}  (n={sizes[label]:,})" for idx, label in enumerate(table.index)
]
ax.set_yticklabels(ytick_labels, fontsize=8, color=INK_SOFT)
ax.set_xlabel(PERIOD, fontsize=10, color=INK)
ax.set_ylabel(COHORT, fontsize=10, color=INK)

title = "heatmap-cohort-retention · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=12)

for spine in ax.spines.values():
    spine.set_visible(False)
ax.tick_params(axis="both", length=0, labelcolor=INK_SOFT)

# Colorbar with theme-adaptive chrome
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, shrink=0.6, aspect=25, pad=0.02)
cbar.set_label(RETENTION, fontsize=8, color=INK)
cbar.ax.tick_params(labelsize=8, labelcolor=INK_SOFT, colors=INK_SOFT)
cbar.outline.set_visible(False)

# Save
plt.tight_layout(pad=1.5)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
