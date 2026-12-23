""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import norm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1, the shaded tails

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

# Constants
LOWER_CUTOFF = -6.0  # tolerance limit: notes flatter than this are heard as out of tune
UPPER_CUTOFF = 6.0  # tolerance limit: notes sharper than this are heard as out of tune
SD_STEPS = np.arange(-4, 5)  # standard deviation steps marked on the x axis

# Columns: set these to your table's column names
DEVIATION = "Pitch deviation from A4 = 440 Hz (cents)"  # role: x
DENSITY = "Probability density (per cent of pitch)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("curve.csv")
# Invented case: sustained notes of a youth string section drift sharp by 2 cents on average
mean_cents, sd_cents = 2.0, 4.0
grid = np.linspace(mean_cents - 4 * sd_cents, mean_cents + 4 * sd_cents, 400)
grid = np.union1d(grid, [LOWER_CUTOFF, UPPER_CUTOFF])  # the fill starts exactly at each cut-off
df = pd.DataFrame({DEVIATION: grid, DENSITY: norm.pdf(grid, mean_cents, sd_cents)})

# Plot: reads only df and the constants above
curve = df[[DEVIATION, DENSITY]].dropna().sort_values(DEVIATION)
xs = curve[DEVIATION].to_numpy(dtype=float)
ys = curve[DENSITY].to_numpy(dtype=float)
# A normal log-density is a parabola in x, so its coefficients give the mean and SD exactly
positive = ys > 0
c2, c1, _ = np.polyfit(xs[positive], np.log(ys[positive]), 2)
mu = -c1 / (2 * c2)
sigma = np.sqrt(-1 / (2 * c2))

p_lower = norm.cdf(LOWER_CUTOFF, mu, sigma)
p_upper = norm.sf(UPPER_CUTOFF, mu, sigma)
p_both = p_lower + p_upper
peak = ys.max()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Each tail is its own fill, from the cut-off (interpolated onto the curve) down to zero
tails = [(xs <= LOWER_CUTOFF, LOWER_CUTOFF), (xs >= UPPER_CUTOFF, UPPER_CUTOFF)]
for mask, cut in tails:
    tail_x = np.sort(np.append(xs[mask], cut))
    tail_y = np.interp(tail_x, xs, ys)
    ax.fill_between(tail_x, 0, tail_y, color=BRAND, alpha=0.55, linewidth=0, zorder=1)

sns.lineplot(data=curve, x=DEVIATION, y=DENSITY, color=BRAND, linewidth=2.6, ax=ax, zorder=3)

for cut, side in ((LOWER_CUTOFF, -1), (UPPER_CUTOFF, 1)):
    cut_y = np.interp(cut, xs, ys)
    ax.vlines(cut, 0, cut_y, color=INK_SOFT, linewidth=1.1, linestyle="--", zorder=2)
    ax.annotate(
        f"limit {cut:+g} ¢",
        xy=(cut, cut_y),
        xytext=(side * 4, 4),
        textcoords="offset points",
        fontsize=8,
        color=INK_SOFT,
        ha="left" if side > 0 else "right",
        va="bottom",
    )
ax.axvline(mu, ymax=0.88, color=INK_MUTED, linewidth=0.9, linestyle=":", zorder=2)

# Probability labels: each tail beside its fill, both tails together above the curve
label_style = {"fontsize": 9, "color": INK, "ha": "center", "va": "bottom", "linespacing": 1.3}
arrow_style = {"arrowstyle": "-", "color": INK_SOFT, "linewidth": 0.9}
for cut, p, side, word in ((LOWER_CUTOFF, p_lower, -1, "flatter"), (UPPER_CUTOFF, p_upper, 1, "sharper")):
    anchor_x = cut + side * 0.6 * sigma
    ax.annotate(
        f"{word} than {cut:+g} ¢\nP = {p:.4f} ({p:.1%})",
        xy=(anchor_x, np.interp(anchor_x, xs, ys) * 0.45),
        xytext=(anchor_x + side * 0.6 * sigma, peak * 0.42),
        arrowprops=arrow_style,
        **label_style,
    )
ax.text(
    0.5,
    0.965,
    f"Out of tune, both tails together: P = {p_both:.4f} ({p_both:.1%})"
    f"   ·   in tune: P = {1 - p_both:.4f} ({1 - p_both:.1%})",
    transform=ax.transAxes,
    fontsize=9,
    color=INK,
    ha="center",
    va="top",
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.6},
)

# Style: x ticks at every standard deviation step, the cut-offs among them
steps = mu + SD_STEPS * sigma
ax.set_xticks(steps, [f"{v:+.1f}\n{'μ' if k == 0 else f'μ{k:+d}σ'}" for k, v in zip(SD_STEPS, steps, strict=True)])
ax.set_xlim(xs.min(), xs.max())
ax.set_ylim(0, peak * 1.22)

title = "Ensemble Tuning Tolerance · density-normal-shaded · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12, fontweight="medium")
ax.set_xlabel(DEVIATION, fontsize=10)
ax.set_ylabel(DENSITY, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, linewidth=0.8)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
