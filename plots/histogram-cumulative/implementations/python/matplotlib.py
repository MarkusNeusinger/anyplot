""" anyplot.ai
histogram-cumulative: Cumulative Histogram
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the curve, position 2 for the reference guides
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERCENTILES = [25, 50, 75, 90]  # reference levels read off the curve

# Columns: set these to your table's column names
SCORE = "Exam Score (points)"  # role: numeric

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
scores = np.concatenate(
    [
        np.random.normal(65, 10, 300),  # Average performers
        np.random.normal(85, 5, 150),  # High performers
        np.random.normal(45, 8, 50),  # Lower performers
    ]
)
df = pd.DataFrame({SCORE: np.clip(scores, 0, 100)})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Cumulative histogram: step outline over a light fill, both from the same bins
ax.hist(df[SCORE], bins=30, cumulative=True, density=True, histtype="step", linewidth=1.8, color=IMPRINT_PALETTE[0])
ax.hist(df[SCORE], bins=30, cumulative=True, density=True, histtype="stepfilled", alpha=0.2, color=IMPRINT_PALETTE[0])

# Percentile guides: each runs from the axis to the curve, its label sits above the guide at the left
for p in PERCENTILES:
    pct_value = np.percentile(df[SCORE], p)
    ax.hlines(p / 100, 0, pct_value, color=IMPRINT_PALETTE[1], linestyle="--", linewidth=1.2)
    ax.vlines(pct_value, 0, p / 100, color=IMPRINT_PALETTE[1], linestyle="--", linewidth=1.2)
    ax.annotate(
        f"{p}th percentile (score ≈ {pct_value:.0f})",
        xy=(0, p / 100),
        xycoords=ax.get_yaxis_transform(),
        xytext=(6, 4),
        textcoords="offset points",
        fontsize=7.5,
        color=INK_SOFT,
        ha="left",
        va="bottom",
        bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
    )

# Style
ax.set_xlabel(SCORE, fontsize=10, color=INK)
ax.set_ylabel("Cumulative Probability", fontsize=10, color=INK)
ax.set_title("histogram-cumulative · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(0, 100)
ax.set_ylim(0, 1.05)

ax.grid(True, alpha=0.15, linestyle="-", linewidth=0.5, color=INK_SOFT)
ax.set_axisbelow(True)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
    ax.spines[s].set_linewidth(0.8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
