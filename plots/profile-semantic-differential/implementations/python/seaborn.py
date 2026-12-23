""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKERS = ["o", "s", "D", "^", "v", "P", "X", "*"]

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
    },
)

# Constants: the seven-point semantic differential scale and its neutral middle
SCALE_MIN = 1
SCALE_MAX = 7
NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left pole"  # role: left_pole
RIGHT_POLE = "Right pole"  # role: right_pole
RESORT = "Ski resort"  # role: group
MEAN_RATING = "Mean rating (1–7)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("ratings.csv")
word_pairs = [
    ("boring", "exciting"),
    ("crowded", "spacious"),
    ("expensive", "affordable"),
    ("old-fashioned", "modern"),
    ("unfriendly", "welcoming"),
    ("demanding slopes", "easy slopes"),
    ("plain", "scenic"),
    ("disorganized", "well organized"),
    ("quiet", "lively"),
    ("unsafe", "safe"),
]
ratings = {
    "Valdrin Peaks": [6.1, 3.2, 2.1, 5.8, 4.6, 2.4, 6.5, 5.9, 6.2, 5.4],
    "Hollow Pine": [4.2, 5.9, 5.6, 3.1, 6.3, 5.7, 5.1, 4.4, 2.6, 6.0],
    "Mount Ostery": [5.0, 4.4, 3.9, 6.3, 4.4, 4.1, 4.2, 6.2, 5.1, 6.1],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, RESORT: resort, MEAN_RATING: values[i]}
        for resort, values in ratings.items()
        for i, (left, right) in enumerate(word_pairs)
    ]
)

# Plot: reads only df and the constants above
poles = df.dropna(subset=[ITEM_ORDER]).drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
rows = poles[ITEM_ORDER].to_numpy(dtype=float)
n_groups = df[RESORT].nunique()
row_limits = (rows.max() + 0.6, rows.min() - 0.6)  # inverted: first item at the top

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Faint row guides and the neutral middle stay behind the profiles
for row in rows:
    ax.axhline(row, color=INK, alpha=0.08, linewidth=0.6, zorder=0)
ax.axvline(NEUTRAL, color=INK_MUTED, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
ax.text(
    NEUTRAL + 0.06, rows.min() - 0.5, "neutral", ha="left", va="center", fontsize=7.5, color=INK_MUTED, style="italic"
)

sns.lineplot(
    data=df,
    x=MEAN_RATING,
    y=ITEM_ORDER,
    hue=RESORT,
    style=RESORT,
    palette=IMPRINT_PALETTE[:n_groups],
    markers=MARKERS[:n_groups],
    dashes=False,
    orient="y",
    estimator=None,
    linewidth=2.0,
    markersize=8,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.0,
    alpha=0.95,
    ax=ax,
    zorder=3,
)

# Left words on the left edge, right words on the right edge of each row
ax.set_ylim(*row_limits)
ax.set_yticks(rows, labels=poles[LEFT_POLE])
ax.set_xlim(SCALE_MIN - 0.25, SCALE_MAX + 0.25)
ax.set_xticks(np.arange(SCALE_MIN, SCALE_MAX + 1))
right_ax = ax.twinx()
right_ax.set_ylim(*row_limits)
right_ax.set_yticks(rows, labels=poles[RIGHT_POLE])

# Style
title = "profile-semantic-differential · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=round(12 * min(1.0, 67 / len(title))), fontweight="medium", color=INK, pad=28)
ax.set_xlabel("")
ax.set_ylabel("")
ax.text(0.5, -0.09, MEAN_RATING, transform=ax.transAxes, ha="center", va="top", fontsize=10, color=INK)
for axis in (ax, right_ax):
    axis.tick_params(axis="y", length=0, labelsize=9, labelcolor=INK, pad=8)
    for side in ("top", "left", "right"):
        axis.spines[side].set_visible(False)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
right_ax.spines["bottom"].set_visible(False)

ax.legend(
    title=RESORT,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncol=n_groups,
    fontsize=8,
    title_fontsize=8,
    frameon=False,
    handlelength=2.4,
    columnspacing=2.0,
    alignment="center",
).set_zorder(5)
plt.setp(ax.get_legend().get_title(), color=INK_SOFT)
for text in ax.get_legend().get_texts():
    text.set_color(INK_SOFT)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
