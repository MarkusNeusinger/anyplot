""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
    },
)


# Constants
P_THRESHOLD = 0.001  # corrected p-values below this read "P < 0.001"


def format_p(p):
    return f"P < {P_THRESHOLD:g}" if p < P_THRESHOLD else f"P = {p:.3f}"


# Columns: set these to your table's column names
PHASE = "Solar cycle phase"  # role: group
WIND_SPEED = "Solar wind speed (km/s)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("solar_wind.csv")
np.random.seed(42)
phase_means = {"Minimum": 415, "Rising": 400, "Maximum": 430, "Declining": 485}
rows_per_phase = 24  # Carrington-rotation averages per phase
df = pd.DataFrame(
    {
        PHASE: np.repeat(list(phase_means), rows_per_phase),
        WIND_SPEED: np.concatenate(
            [np.random.gamma(36, mean / 36, rows_per_phase) for mean in phase_means.values()]
        ).round(1),
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[PHASE, WIND_SPEED])
groups = list(pd.unique(data[PHASE]))
samples = [data.loc[data[PHASE] == g, WIND_SPEED].to_numpy() for g in groups]
n_groups = len(groups)

# Pairwise t tests with the SD pooled over all groups, Benjamini-Hochberg over every pair
dof = sum(len(s) for s in samples) - n_groups
pooled_var = sum((len(s) - 1) * s.var(ddof=1) for s in samples if len(s) > 1) / dof
pairs = list(combinations(range(n_groups), 2))
t_values = [
    (samples[i].mean() - samples[j].mean()) / np.sqrt(pooled_var * (1 / len(samples[i]) + 1 / len(samples[j])))
    for i, j in pairs
]
raw_p = [2 * stats.t.sf(abs(t), dof) for t in t_values]
corrected_p = stats.false_discovery_control(raw_p, method="bh") if pairs else []

# Bracket levels: short spans first, each on the lowest level clear of the marks and brackets below it
group_top = [s.max() for s in samples]
data_low, data_high = data[WIND_SPEED].min(), data[WIND_SPEED].max()
span = data_high - data_low
step = 0.105 * span
gap = 0.045 * span
tick = 0.025 * span
placed = []
for (i, j), p in sorted(zip(pairs, corrected_p, strict=True), key=lambda item: (item[0][1] - item[0][0], item[0][0])):
    # The end ticks hang below the bar, so the gap is measured from their tips
    y = max(group_top[i : j + 1]) + tick + gap
    y = max([y] + [y_below + step for a, b, y_below, _ in placed if a <= j and i <= b])
    placed.append((i, j, y, p))
bracket_top = max((y for *_, y, _ in placed), default=data_high)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.boxplot(
    data=data,
    x=PHASE,
    y=WIND_SPEED,
    hue=PHASE,
    order=groups,
    palette=IMPRINT_PALETTE[:n_groups],
    saturation=1,
    width=0.55,
    linewidth=1.4,
    linecolor=INK_SOFT,
    whis=1.5,
    medianprops={"color": INK, "linewidth": 2.2},
    flierprops={"marker": "o", "markersize": 6, "markerfacecolor": "none", "markeredgecolor": INK_SOFT},
    legend=False,
    ax=ax,
)

for i, j, y, p in placed:
    ax.plot([i, i, j, j], [y - tick, y, y, y - tick], color=INK, linewidth=1.3, solid_capstyle="butt")
    ax.text((i + j) / 2, y + 0.01 * span, format_p(p), ha="center", va="bottom", fontsize=8, color=INK)

# Style
ax.set_title("box-significance-brackets · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(PHASE, fontsize=10)
ax.set_ylabel(WIND_SPEED, fontsize=10)
ax.tick_params(axis="both", labelsize=8, length=0)
ax.set_ylim(data_low - 0.06 * span, bracket_top + 0.075 * span)
ax.yaxis.grid(True, linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)
fig.text(
    0.01,
    0.015,
    f"Two-sided t tests with the SD pooled over all {n_groups} groups; "
    f"P values Benjamini-Hochberg corrected over all {len(pairs)} pairs",
    fontsize=7.5,
    color=INK_SOFT,
    ha="left",
    va="bottom",
)

# Save
plt.tight_layout(rect=(0, 0.04, 1, 1))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
