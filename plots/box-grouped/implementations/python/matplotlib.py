""" anyplot.ai
box-grouped: Grouped Box Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
DEPARTMENT = "Department"  # role: category
LEVEL = "Experience Level"  # role: subcategory
SCORE = "Performance Score (0-100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
# Employee performance scores across departments and experience levels
np.random.seed(42)
rows = []
for cat_idx, cat in enumerate(["Sales", "Engineering", "Marketing", "Support"]):
    for sub_idx, sub in enumerate(["Junior", "Mid-Level", "Senior"]):
        # Vary base performance by department (Sales lower, Support higher)
        base = 55 + sub_idx * 12 + cat_idx * 5
        variance = 15 - sub_idx * 3
        n_points = np.random.randint(30, 60)
        scores = np.random.normal(base, variance, n_points)
        # Add outliers to some groups
        if np.random.random() > 0.6:
            outliers = np.random.choice([base - 25, base + 25], size=np.random.randint(1, 3))
            scores = np.concatenate([scores, outliers])
        rows.extend({DEPARTMENT: cat, LEVEL: sub, SCORE: v} for v in np.clip(scores, 0, 100))
df = pd.DataFrame(rows)

# Plot
title = "box-grouped · python · matplotlib · anyplot.ai"
title_fontsize = round(12 * 67 / len(title)) if len(title) > 67 else 12

# Departments ordered by overall median score, best to worst
departments = df.groupby(DEPARTMENT)[SCORE].median().sort_values(ascending=False).index.tolist()
levels = list(df[LEVEL].unique())
n_levels = len(levels)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

box_width = 0.75 / n_levels
group_gap = 0.4
group_step = n_levels * box_width + group_gap

# One boxplot call per level, so each level keeps its own color across departments
for lvl_idx, level in enumerate(levels):
    positions = [dept_idx * group_step + lvl_idx * box_width for dept_idx in range(len(departments))]
    box_data = [df.loc[(df[DEPARTMENT] == dept) & (df[LEVEL] == level), SCORE] for dept in departments]

    bp = ax.boxplot(
        box_data,
        positions=positions,
        widths=box_width * 0.8,
        patch_artist=True,
        showfliers=True,
        showmeans=True,
        flierprops={"marker": "o", "markerfacecolor": IMPRINT_PALETTE[lvl_idx], "markersize": 6.5, "alpha": 0.7},
        medianprops={"color": INK, "linewidth": 1.5},
        meanprops={
            "marker": "D",
            "markerfacecolor": PAGE_BG,
            "markeredgecolor": INK,
            "markersize": 7,
            "markeredgewidth": 1,
        },
        whiskerprops={"color": INK_SOFT, "linewidth": 1},
        capprops={"color": INK_SOFT, "linewidth": 1},
        boxprops={"linewidth": 1},
    )

    for patch in bp["boxes"]:
        patch.set_facecolor(IMPRINT_PALETTE[lvl_idx])
        patch.set_alpha(0.85)
        patch.set_edgecolor(INK_SOFT)

# One tick per department, centered under its cluster
ax.set_xticks(
    [dept_idx * group_step + (n_levels - 1) * box_width / 2 for dept_idx in range(len(departments))],
    departments,
    fontsize=8,
    color=INK,
)
# Bold the top-performing department as a focal point
ax.get_xticklabels()[0].set_fontweight("bold")

ax.set_xlabel(DEPARTMENT, fontsize=10, color=INK)
ax.set_ylabel(SCORE, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

# Legend (box color explains the experience level)
legend_patches = [
    plt.Rectangle((0, 0), 1, 1, facecolor=IMPRINT_PALETTE[i], edgecolor=INK_SOFT, alpha=0.85) for i in range(n_levels)
]
mean_handle = Line2D(
    [], [], marker="D", linestyle="none", markerfacecolor=PAGE_BG, markeredgecolor=INK, markersize=7, markeredgewidth=1
)
leg = ax.legend(
    [*legend_patches, mean_handle],
    [*levels, "Mean"],
    title=LEVEL,
    loc="upper left",
    bbox_to_anchor=(1.01, 1),
    fontsize=8,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
leg.get_title().set_color(INK_SOFT)
leg.get_title().set_fontsize(8)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Subtle y-only grid
ax.yaxis.grid(True, alpha=0.12, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
    ax.spines[s].set_linewidth(1)

# Value axis follows the data (not forced to zero) and stops just above the top score
ax.set_ylim(np.floor(df[SCORE].min() / 10) * 10 - 5, df[SCORE].max() + 5)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
