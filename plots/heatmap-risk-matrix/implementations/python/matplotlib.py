"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Prevent this file (matplotlib.py) from shadowing the matplotlib package
_d = os.path.dirname(os.path.abspath(__file__))
while _d in sys.path:
    sys.path.remove(_d)

import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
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
ZONES = [("Low (1–4)", 2), ("Medium (5–9)", 7), ("High (10–16)", 13), ("Critical (20–25)", 22)]  # label, sample score

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category
JITTER_X = "Jitter x"  # role: extra
JITTER_Y = "Jitter y"  # role: extra
LABEL_DX = "Label dx"  # role: extra
LABEL_DY = "Label dy"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
np.random.seed(42)
# (risk, likelihood, impact, category, label dx, label dy); label offsets keep crowded cells readable
rows = [
    ("Supply Chain\nDisruption", 4, 4, "Operational", -0.25, 0.28),
    ("Data Breach", 3, 5, "Technical", 0.0, 0.28),
    ("Budget\nOverrun", 4, 3, "Financial", 0.0, -0.28),
    ("Key Staff\nTurnover", 3, 3, "Operational", -0.18, -0.28),
    ("Regulatory\nChange", 2, 4, "Financial", -0.10, -0.28),
    ("Server\nOutage", 3, 4, "Technical", 0.16, -0.28),
    ("Scope\nCreep", 4, 2, "Operational", 0.0, 0.28),
    ("Vendor\nFailure", 2, 3, "Financial", 0.0, 0.28),
    ("Cyber\nAttack", 2, 5, "Technical", 0.0, 0.28),
    ("Market\nShift", 3, 2, "Financial", 0.0, -0.28),
    ("Power\nFailure", 1, 4, "Technical", 0.0, 0.28),
    ("Deadline\nSlip", 5, 2, "Operational", 0.0, 0.28),
    ("Equipment\nWear", 1, 1, "Operational", 0.0, 0.26),
    ("Minor\nDelay", 2, 1, "Financial", 0.0, 0.26),
]
jitter = np.random.uniform(-0.15, 0.15, (len(rows), 2))
df = pd.DataFrame(
    {
        RISK: [r[0] for r in rows],
        LIKELIHOOD: [r[1] for r in rows],
        IMPACT: [r[2] for r in rows],
        CATEGORY: [r[3] for r in rows],
        JITTER_X: jitter[:, 0],
        JITTER_Y: jitter[:, 1],
        LABEL_DX: [r[4] for r in rows],
        LABEL_DY: [r[5] for r in rows],
    }
)

# Plot: reads only df and the constants above
n_lik, n_imp = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)
max_score = n_lik * n_imp

# Risk colormap: Imprint green (low) → amber → ochre → matte red (critical)
cmap = LinearSegmentedColormap.from_list(
    "risk_matrix", [IMPRINT_PALETTE[0], ANYPLOT_AMBER, IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]], N=256
)

# Category colors — Imprint palette positions in first-appearance order
categories = list(df[CATEGORY].drop_duplicates())
category_colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}

# Square canvas (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.17, right=0.83, top=0.92, bottom=0.24)

# Draw cells with rounded rectangles; score in bottom-left corner to reduce crowding
for i in range(n_lik):
    for j in range(n_imp):
        score = (i + 1) * (j + 1)
        color = cmap(score / max_score)
        rect = mpatches.FancyBboxPatch(
            (j, i), 1, 1, boxstyle="round,pad=0.02", facecolor=color, edgecolor=PAGE_BG, linewidth=2.5
        )
        ax.add_patch(rect)
        score_color = INK if score < 10 else "white"
        ax.text(
            j + 0.13,
            i + 0.12,
            str(score),
            ha="left",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color=score_color,
            alpha=0.58,
            zorder=3,
        )

# Zone boundary dashed lines
zone_boundaries = [
    ([0, 1, 2, 3, 4, 5], [4, 3, 2, 1, 1, 1]),
    ([0, 1, 2, 3, 4, 5], [5, 5, 4, 3, 2, 2]),
    ([2, 3, 4, 5], [5, 5, 5, 4]),
]
for xs, ys in zone_boundaries:
    ax.plot(xs, ys, color="white", linewidth=2.0, linestyle="--", alpha=0.65, zorder=3)

# Risk markers with jitter
for _, row in df.astype({LIKELIHOOD: float, IMPACT: float}).iterrows():
    x = (row[IMPACT] - 1) + 0.5 + row[JITTER_X]
    y = (row[LIKELIHOOD] - 1) + 0.5 + row[JITTER_Y]
    score = row[LIKELIHOOD] * row[IMPACT]
    msize = 18 if score >= 20 else (15 if score >= 10 else (12 if score >= 5 else 10))

    ax.plot(
        x,
        y,
        "o",
        markersize=msize,
        color=category_colors[row[CATEGORY]],
        markeredgecolor="white",
        markeredgewidth=2.0,
        zorder=5,
        alpha=0.92,
    )

    label = ax.text(
        x + row[LABEL_DX],
        y + row[LABEL_DY],
        row[RISK],
        ha="center",
        va="top" if row[LABEL_DY] < 0 else "bottom",
        fontsize=7,
        fontweight="bold",
        color=INK,
        zorder=6,
        linespacing=0.85,
    )
    label.set_path_effects([pe.withStroke(linewidth=4.0, foreground=PAGE_BG)])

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
        color="w",
        markerfacecolor=category_colors[cat],
        markersize=9,
        markeredgecolor="white",
        markeredgewidth=1.5,
        label=cat,
    )
    for cat in categories
]
zone_info = [(label, cmap(score / max_score)) for label, score in ZONES]
zone_handles = [
    mpatches.Patch(facecolor=color, edgecolor=INK_MUTED, linewidth=0.5, label=label) for label, color in zone_info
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
