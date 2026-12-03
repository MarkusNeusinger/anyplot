""" anyplot.ai
count-basic: Basic Count Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-03
"""

import os
import sys


sys.path.pop(0)
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

# Columns: set this to your table's column name
RESPONSE = "Survey Response"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
np.random.seed(42)
levels = ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"]
weights = [0.15, 0.35, 0.25, 0.18, 0.07]
df = pd.DataFrame({RESPONSE: np.random.choice(levels, size=200, p=weights)})

# Plot: count the raw observations, sorted by frequency (descending)
tally = df[RESPONSE].value_counts()
categories = tally.index.to_numpy()
counts = tally.to_numpy()
percentages = counts / counts.sum() * 100

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Basic variant: one color for every bar, no per-bar emphasis.
bars = ax.bar(categories, counts, color=BRAND, edgecolor=PAGE_BG, linewidth=1.5, width=0.62)

# Direct count + share labels above each bar
ax.bar_label(
    bars,
    labels=[f"{c}\n{p:.0f}%" for c, p in zip(counts, percentages, strict=True)],
    padding=10,
    fontsize=10,
    color=INK,
    linespacing=1.3,
)

# Style
ax.set_xlabel(RESPONSE, fontsize=10, color=INK)
ax.set_ylabel("Number of Responses", fontsize=10, color=INK)
ax.set_title("count-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

# Zero baseline, headroom for the two-line bar labels, whole-number count ticks
ax.set_ylim(0, counts.max() * 1.3)
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
ax.yaxis.grid(True, color=INK, alpha=0.08, linewidth=0.8, zorder=0)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
