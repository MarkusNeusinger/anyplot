"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the matplotlib package
_d = os.path.dirname(os.path.abspath(__file__))
while _d in sys.path:
    sys.path.remove(_d)

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution semantic anchor

# Constants
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]  # rating 1..5
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # rating 1..5
# Risk zones: label, highest score in the zone, cell color (green → amber → ochre → red), text color on that fill
ZONES = [
    ("Low (1–4)", 4, IMPRINT_PALETTE[0], "#1A1A17"),
    ("Medium (5–9)", 9, ANYPLOT_AMBER, "#1A1A17"),
    ("High (10–16)", 16, IMPRINT_PALETTE[3], "#1A1A17"),
    ("Critical (20–25)", 25, IMPRINT_PALETTE[4], "#FFFFFF"),
]

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category
JITTER_X = "Jitter x"  # role: extra
JITTER_Y = "Jitter y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
np.random.seed(42)
rows = [
    ("Supply Chain\nDisruption", 4, 4, "Operational"),
    ("Data Breach", 3, 5, "Technical"),
    ("Budget\nOverrun", 4, 3, "Financial"),
    ("Key Staff\nTurnover", 3, 3, "Operational"),
    ("Regulatory\nChange", 2, 4, "Financial"),
    ("Server\nOutage", 3, 4, "Technical"),
    ("Scope\nCreep", 4, 2, "Operational"),
    ("Vendor\nFailure", 2, 3, "Financial"),
    ("Cyber\nAttack", 2, 5, "Technical"),
    ("Market\nShift", 3, 2, "Financial"),
    ("Power\nFailure", 1, 4, "Technical"),
    ("Deadline\nSlip", 5, 2, "Operational"),
    ("Equipment\nWear", 1, 1, "Operational"),
    ("Minor\nDelay", 2, 1, "Financial"),
]
jitter = np.random.uniform(-1, 1, (len(rows), 2)) * [0.05, 0.03]
df = pd.DataFrame(
    {
        RISK: [r[0] for r in rows],
        LIKELIHOOD: [r[1] for r in rows],
        IMPACT: [r[2] for r in rows],
        CATEGORY: [r[3] for r in rows],
        JITTER_X: jitter[:, 0],
        JITTER_Y: jitter[:, 1],
    }
)

# Plot: reads only df and the constants above
n_lik, n_imp = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)

# Category colors — Imprint palette positions in first-appearance order
categories = list(df[CATEGORY].drop_duplicates())
category_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}

# Square canvas (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.17, right=0.83, top=0.92, bottom=0.24)

# Cells: one fill per risk zone, so the cells and the Risk Level legend agree; score in the top-left corner
zone_grid = np.zeros((n_lik, n_imp), dtype=int)
for i in range(n_lik):
    for j in range(n_imp):
        score = (i + 1) * (j + 1)
        zone_grid[i, j] = next(k for k, zone in enumerate(ZONES) if score <= zone[1])
        _, _, fill, ink = ZONES[zone_grid[i, j]]
        ax.add_patch(
            mpatches.FancyBboxPatch(
                (j, i), 1, 1, boxstyle="round,pad=0.02", facecolor=fill, edgecolor=PAGE_BG, linewidth=2.5
            )
        )
        ax.text(j + 0.09, i + 0.92, str(score), ha="left", va="top", fontsize=9, fontweight="bold", color=ink, zorder=3)

# Zone boundaries: dashed lines along the cell edges where the zone changes
for i in range(n_lik):
    for j in range(n_imp):
        if j + 1 < n_imp and zone_grid[i, j] != zone_grid[i, j + 1]:
            ax.plot([j + 1, j + 1], [i, i + 1], color=INK, linewidth=2.0, linestyle="--", zorder=4)
        if i + 1 < n_lik and zone_grid[i, j] != zone_grid[i + 1, j]:
            ax.plot([j, j + 1], [i + 1, i + 1], color=INK, linewidth=2.0, linestyle="--", zorder=4)

# Risk markers with slight jitter, labels below the marker inside the cell
for _, row in df.astype({LIKELIHOOD: float, IMPACT: float}).iterrows():
    cx, cy = row[IMPACT] - 0.5, row[LIKELIHOOD] - 0.5
    score = row[LIKELIHOOD] * row[IMPACT]
    zone_ink = next((zone[3] for zone in ZONES if score <= zone[1]), ZONES[-1][3])
    msize = 17 if score >= 20 else (15 if score >= 10 else (13 if score >= 5 else 11))

    ax.plot(
        cx + row[JITTER_X],
        cy + 0.1 + row[JITTER_Y],
        "o",
        markersize=msize,
        color=category_colors[row[CATEGORY]],
        markeredgecolor="white",
        markeredgewidth=2.0,
        zorder=5,
    )
    ax.text(
        cx,
        cy - 0.14,
        row[RISK],
        ha="center",
        va="top",
        fontsize=6.5,
        fontweight="bold",
        color=zone_ink,
        zorder=6,
        linespacing=1.1,
        clip_on=True,
    )

# Style
ax.set_xlim(0, n_imp)
ax.set_ylim(0, n_lik)
ax.set_xticks(np.arange(n_imp) + 0.5, IMPACT_LEVELS, fontsize=8, color=INK_SOFT)
ax.set_yticks(np.arange(n_lik) + 0.5, LIKELIHOOD_LEVELS, fontsize=8, color=INK_SOFT)
ax.set_xlabel(IMPACT, fontsize=10, labelpad=10, color=INK)
ax.set_ylabel(LIKELIHOOD, fontsize=10, labelpad=10, color=INK)
ax.tick_params(axis="both", length=0, colors=INK_SOFT)

title = "heatmap-risk-matrix · python · matplotlib · anyplot.ai"
title_n = len(title)
title_fontsize = max(8, round(12 * 67 / title_n)) if title_n > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=14)

for spine in ax.spines.values():
    spine.set_visible(False)

# Legends — placed horizontally below the matrix
cat_handles = [
    Line2D(
        [0],
        [0],
        marker="o",
        linestyle="none",
        markerfacecolor=category_colors[cat],
        markersize=9,
        markeredgecolor="white",
        markeredgewidth=1.5,
        label=cat,
    )
    for cat in categories
]
zone_handles = [
    mpatches.Patch(facecolor=fill, edgecolor=INK_MUTED, linewidth=0.5, label=label) for label, _, fill, _ in ZONES
]

leg1 = ax.legend(
    handles=cat_handles,
    title=CATEGORY,
    fontsize=8,
    title_fontsize=9,
    loc="upper left",
    bbox_to_anchor=(0.0, -0.115),
    ncols=3,
    frameon=True,
    handletextpad=0.5,
    columnspacing=1.0,
)
leg1.get_frame().set_facecolor(ELEVATED_BG)
leg1.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg1.get_texts(), color=INK_SOFT)
leg1.get_title().set_color(INK)
ax.add_artist(leg1)

leg2 = ax.legend(
    handles=zone_handles,
    title="Risk Level",
    fontsize=8,
    title_fontsize=9,
    loc="upper left",
    bbox_to_anchor=(0.0, -0.225),
    ncols=4,
    frameon=True,
    handletextpad=0.5,
    columnspacing=1.0,
)
leg2.get_frame().set_facecolor(ELEVATED_BG)
leg2.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg2.get_texts(), color=INK_SOFT)
leg2.get_title().set_color(INK)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
