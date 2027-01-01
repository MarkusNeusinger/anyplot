"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
DARK_TEXT = "#1A1A17"  # names and scores on green, yellow and orange cells
LIGHT_TEXT = "#FAF8F1"  # names and scores on red cells
# (label, highest score of the level, flat fill, text color); a score above the last bound counts as Critical
ZONES = [
    ("Low (1–4)", 4, IMPRINT_PALETTE[0], DARK_TEXT),
    ("Medium (5–9)", 9, ANYPLOT_AMBER, DARK_TEXT),
    ("High (10–16)", 16, IMPRINT_PALETTE[3], DARK_TEXT),
    ("Critical (20–25)", np.inf, IMPRINT_PALETTE[4], LIGHT_TEXT),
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
# (risk, likelihood, impact, category)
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
jitter = np.random.uniform(-0.15, 0.15, (len(rows), 2))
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


def zone_of(score):
    """First zone whose upper bound holds the score."""
    return next((z for z in ZONES if score <= z[1]), ZONES[-1])


# The grid is 5 x 5; ratings outside 1 to 5 are drawn in the nearest edge cell
n_lik, n_imp = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)
lik_ticks, imp_ticks = LIKELIHOOD_LEVELS, IMPACT_LEVELS

# Category colors — Imprint positions in first-appearance order, skipping the zone hues
# (green Low, ochre High, red Critical) so no marker vanishes into a cell of its own color
MARKER_PALETTE = [c for c in IMPRINT_PALETTE if c not in {z[2] for z in ZONES}]
categories = list(df[CATEGORY].drop_duplicates())
category_colors = {cat: MARKER_PALETTE[i % len(MARKER_PALETTE)] for i, cat in enumerate(categories)}

# Square canvas (2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.13, right=0.95, top=0.93, bottom=0.24)

# Flat cells colored by risk level; the score sits in the bottom-left corner
for i in range(n_lik):
    for j in range(n_imp):
        score = (i + 1) * (j + 1)
        _, _, fill, text_color = zone_of(score)
        rect = mpatches.FancyBboxPatch(
            (j, i), 1, 1, boxstyle="round,pad=0.02", facecolor=fill, edgecolor=PAGE_BG, linewidth=2.5
        )
        ax.add_patch(rect)
        ax.text(
            j + 0.09,
            i + 0.08,
            str(score),
            ha="left",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color=text_color,
            zorder=3,
        )

# Risk markers in the lower part of the cell; the name fills the upper part
for _, row in df.astype({LIKELIHOOD: float, IMPACT: float}).iterrows():
    col = np.clip(row[IMPACT], 1, n_imp) - 1
    line = np.clip(row[LIKELIHOOD], 1, n_lik) - 1
    x = col + 0.60 + row[JITTER_X] * 0.5
    y = line + 0.33 + row[JITTER_Y] * 0.4
    score = row[LIKELIHOOD] * row[IMPACT]
    msize = 16 if score >= 20 else (14 if score >= 10 else (12 if score >= 5 else 10))
    _, _, _, text_color = zone_of(score)

    ax.plot(
        x,
        y,
        "o",
        markersize=msize,
        color=category_colors[row[CATEGORY]],
        markeredgecolor=DARK_TEXT,
        markeredgewidth=2.2,
        zorder=5,
    )

    ax.text(
        col + 0.5,
        line + 0.88,
        row[RISK],
        ha="center",
        va="top",
        fontsize=8,
        fontweight="bold",
        color=text_color,
        zorder=6,
        linespacing=1.1,
    )

# Style
ax.set_xlim(0, n_imp)
ax.set_ylim(0, n_lik)
ax.set_xticks(np.arange(n_imp) + 0.5, imp_ticks, fontsize=8, color=INK_SOFT)
ax.set_yticks(np.arange(n_lik) + 0.5, lik_ticks, fontsize=8, color=INK_SOFT)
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
        markeredgecolor=DARK_TEXT,
        markeredgewidth=1.8,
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
