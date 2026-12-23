""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os
from itertools import combinations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STAR_LEVELS = [(0.001, "***"), (0.01, "**"), (0.05, "*")]  # corrected P at or below the threshold


def stars(p):
    """Significance stars for a corrected P value, 'ns' above the largest threshold."""
    return next((label for limit, label in STAR_LEVELS if p <= limit), "ns")


# Columns: set these to your table's column names
TREATMENT = "Heat treatment"  # role: group
STRENGTH = "Ultimate tensile strength (MPa)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_tests.csv")
np.random.seed(42)
specimens = {
    "Annealed": (612, 16, 14),
    "Normalized": (628, 18, 14),
    "Quench + temper 650 °C": (641, 20, 15),
    "Quench + temper 550 °C": (686, 24, 15),
}
rows = []
for treatment, (mean, sd, count) in specimens.items():
    rows += [(treatment, value) for value in np.random.normal(mean, sd, count).round(1)]
rows += [("Normalized", 688.4), ("Quench + temper 650 °C", 571.3)]  # one flawed coupon per group
df = pd.DataFrame(rows, columns=[TREATMENT, STRENGTH])

# Plot: reads only df and the constants above
data = df.dropna(subset=[TREATMENT, STRENGTH])
groups = list(dict.fromkeys(data[TREATMENT]))
values = [data.loc[data[TREATMENT] == g, STRENGTH].to_numpy(dtype=float) for g in groups]
positions = np.arange(1, len(groups) + 1)

# Pairwise t tests with the SD pooled over all groups, Benjamini-Hochberg over every tested pair
counts = np.array([len(v) for v in values])
means = np.array([v.mean() for v in values])
dof = int((counts - 1).sum())
pooled_sd = np.sqrt(sum(((v - v.mean()) ** 2).sum() for v in values) / dof)
pairs = list(combinations(range(len(groups)), 2))
raw_p = [
    2 * stats.t.sf(abs(means[a] - means[b]) / (pooled_sd * np.sqrt(1 / counts[a] + 1 / counts[b])), dof)
    for a, b in pairs
]
adj_p = stats.false_discovery_control(raw_p, method="bh") if pairs else []

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

box = ax.boxplot(
    values,
    positions=positions,
    widths=0.5,
    whis=1.5,
    patch_artist=True,
    tick_labels=groups,
    medianprops={"color": INK, "linewidth": 2.0},
    whiskerprops={"color": INK_SOFT, "linewidth": 1.2},
    capprops={"color": INK_SOFT, "linewidth": 1.2},
    boxprops={"edgecolor": INK_SOFT, "linewidth": 1.2},
)
for i, (patch, fliers) in enumerate(zip(box["boxes"], box["fliers"], strict=True)):
    patch.set_facecolor(IMPRINT_PALETTE[i])
    patch.set_alpha(0.85)
    fliers.set(
        marker="o",
        markersize=6,
        markerfacecolor=IMPRINT_PALETTE[i],
        markeredgecolor=INK_SOFT,
        markeredgewidth=0.8,
        linestyle="none",
    )

# Brackets: each sits above every mark of the groups it spans and above every bracket it overlaps
low = min(v.min() for v in values)
high = max(v.max() for v in values)
span = high - low
gap = 0.06 * span
tick = 0.022 * span
level_step = 0.14 * span  # tick + label offset + label height + clearance
tops = [v.max() for v in values]
placed = []
order = sorted(range(len(pairs)), key=lambda k: (pairs[k][1] - pairs[k][0], pairs[k][0]))
for k in order:
    a, b = pairs[k]
    y = max(tops[a : b + 1]) + gap
    for pa, pb, py in placed:
        if pa <= b and a <= pb:
            y = max(y, py + level_step)
    placed.append((a, b, y))
    x1, x2 = positions[a], positions[b]
    ax.plot([x1, x1, x2, x2], [y - tick, y, y, y - tick], color=INK, linewidth=1.2, solid_capstyle="butt")
    significant = adj_p[k] <= STAR_LEVELS[-1][0]
    ax.annotate(
        stars(adj_p[k]),
        xy=((x1 + x2) / 2, y),
        xytext=(0, 1.5 if significant else 2.5),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=10 if significant else 8,
        color=INK if significant else INK_MUTED,
    )

top_bracket = max((py for _, _, py in placed), default=high)
ax.set_ylim(low - 0.08 * span, top_bracket + 0.09 * span)

# Style
title = "box-significance-brackets · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(TREATMENT, fontsize=10, color=INK)
ax.set_ylabel(STRENGTH, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

thresholds = " · ".join(f"{label} P ≤ {limit:g}" for limit, label in reversed(STAR_LEVELS))
caption = (
    f"Two-sided t tests, SD pooled over all {len(groups)} groups (df = {dof}); "
    f"P values Benjamini–Hochberg corrected over all {len(pairs)} pairs.\n"
    f"{thresholds} · ns P > {STAR_LEVELS[-1][0]:g}"
)
fig.text(0.5, 0.02, caption, ha="center", va="bottom", fontsize=8, color=INK_SOFT, linespacing=1.5)

fig.subplots_adjust(left=0.09, right=0.98, top=0.91, bottom=0.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
