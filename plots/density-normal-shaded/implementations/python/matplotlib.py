""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import norm


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — a single-series plot uses it alone

# Constants: the distribution and the tolerance limits whose tails are shaded
MEAN = 900.0  # mean loaf weight (g)
SD = 20.0  # standard deviation of loaf weight (g)
LOWER_CUTOFF = 865.0  # lightest loaf still within tolerance (g)
UPPER_CUTOFF = 945.0  # heaviest loaf still within tolerance (g)

# Columns: set these to your table's column names
LOAF_WEIGHT = "Sourdough loaf weight (g)"  # role: x
DENSITY = "Probability density (per g)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("normal_curve.csv")
grid = np.linspace(MEAN - 4 * SD, MEAN + 4 * SD, 400)
weights = np.union1d(grid, [LOWER_CUTOFF, UPPER_CUTOFF])
df = pd.DataFrame({LOAF_WEIGHT: weights, DENSITY: norm.pdf(weights, MEAN, SD)})

# Plot: reads only df and the constants above
p_lower = norm.cdf(LOWER_CUTOFF, MEAN, SD)
p_upper = norm.sf(UPPER_CUTOFF, MEAN, SD)
x = df[LOAF_WEIGHT]
y = df[DENSITY]
peak = y.max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Two tails filled separately, each from the curve down to zero, starting exactly at its cut-off
ax.fill_between(x, y, 0, where=x <= LOWER_CUTOFF, color=BRAND, alpha=0.55, linewidth=0, interpolate=True)
ax.fill_between(x, y, 0, where=x >= UPPER_CUTOFF, color=BRAND, alpha=0.55, linewidth=0, interpolate=True)
ax.plot(x, y, color=BRAND, linewidth=2.8)

for cutoff in (LOWER_CUTOFF, UPPER_CUTOFF):
    ax.vlines(cutoff, 0, norm.pdf(cutoff, MEAN, SD), color=INK_SOFT, linewidth=1.2, linestyles="--")

# Probability labels beside each tail, from the CDF (includes the area beyond the axis ends)
label_box = {"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8}
ax.annotate(
    f"Lower tail alone: {p_lower:.2%}\ntoo light, below {LOWER_CUTOFF:g} g",
    xy=(LOWER_CUTOFF - 0.6 * SD, norm.pdf(LOWER_CUTOFF - 0.6 * SD, MEAN, SD) * 0.5),
    xytext=(MEAN - 2.85 * SD, peak * 0.42),
    fontsize=9,
    color=INK,
    ha="center",
    bbox=label_box,
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 1.0},
)
ax.annotate(
    f"Upper tail alone: {p_upper:.2%}\ntoo heavy, above {UPPER_CUTOFF:g} g",
    xy=(UPPER_CUTOFF + 0.4 * SD, norm.pdf(UPPER_CUTOFF + 0.4 * SD, MEAN, SD) * 0.5),
    xytext=(MEAN + 2.85 * SD, peak * 0.42),
    fontsize=9,
    color=INK,
    ha="center",
    bbox=label_box,
    arrowprops={"arrowstyle": "-", "color": INK_SOFT, "linewidth": 1.0},
)
ax.text(
    MEAN,
    peak * 0.38,
    f"Within tolerance\n{1 - p_lower - p_upper:.2%}",
    fontsize=9,
    color=INK_SOFT,
    ha="center",
    va="center",
)
ax.text(
    0.99,
    0.97,
    f"Both tails together: {p_lower + p_upper:.2%} of loaves out of tolerance\n"
    f"Normal distribution, mean {MEAN:g} g, standard deviation {SD:g} g",
    transform=ax.transAxes,
    fontsize=8,
    color=INK_SOFT,
    ha="right",
    va="top",
)

# Style: standard deviation steps and the cut-offs marked on the x axis
sd_steps = MEAN + SD * np.arange(-4, 5)
sd_labels = [f"{v:g}\n{k:+d} SD" if k else f"{v:g}\nmean" for v, k in zip(sd_steps, range(-4, 5), strict=True)]
ax.set_xticks(sd_steps, sd_labels)
ax.set_xticks([LOWER_CUTOFF, UPPER_CUTOFF], [f"{LOWER_CUTOFF:g}", f"{UPPER_CUTOFF:g}"], minor=True)
ax.tick_params(axis="x", which="minor", length=6, width=1.2, colors=INK, labelsize=8, pad=24, labelcolor=INK)
ax.tick_params(axis="both", which="major", labelsize=8, colors=INK_SOFT, length=0)
for tick in ax.get_xticklabels(minor=True):
    tick.set_fontweight("bold")

ax.set_xlim(x.min(), x.max())
ax.set_ylim(0, peak * 1.12)
ax.set_xlabel(LOAF_WEIGHT, fontsize=10, color=INK)
ax.set_ylabel(DENSITY, fontsize=10, color=INK)
ax.set_title(
    "density-normal-shaded · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.set_axisbelow(True)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
