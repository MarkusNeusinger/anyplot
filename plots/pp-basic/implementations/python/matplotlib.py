"""anyplot.ai
pp-basic: Probability-Probability (P-P) Plot
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-16
"""

import os
import sys


# This file is named matplotlib.py; drop the script dir from sys.path so
# `import matplotlib` resolves to the installed package, not this module.
_script_dir = os.path.abspath(os.path.dirname(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != _script_dir]

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import norm  # noqa: E402


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — always the first series

# Columns: set these to your table's column names
STRENGTH = "Tensile strength (MPa)"  # role: observed
DISTRIBUTION = "Theoretical distribution"  # role: theoretical_distribution

# Data — manufacturing quality control: bolt tensile strength (MPa)
# A small secondary-supplier batch creates a heavier upper tail, so the
# sample departs from normality in the classic P-P S-shape.
# Replace this block with your own table, for example df = pd.read_csv("bolts.csv")
rng = np.random.default_rng(42)
primary_batch = rng.normal(loc=840, scale=35, size=160)
secondary_batch = rng.normal(loc=910, scale=28, size=40)
df = pd.DataFrame({STRENGTH: np.concatenate([primary_batch, secondary_batch]), DISTRIBUTION: "Normal"})

# Plot
observed_sorted = np.sort(df[STRENGTH].dropna().to_numpy())
sample_size = len(observed_sorted)
empirical_cdf = np.arange(1, sample_size + 1) / (sample_size + 1)

mu, sigma = observed_sorted.mean(), observed_sorted.std(ddof=0)
theoretical_cdf = norm.cdf((observed_sorted - mu) / sigma)

# Square canvas keeps the 45-degree diagonal meaningful (→ 2400×2400 px)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# 95% confidence band from order-statistic variance of the cumulative probabilities
band_x = np.linspace(0, 1, 200)
se = np.sqrt(band_x * (1 - band_x) / sample_size)
ax.fill_between(
    band_x, band_x - 1.96 * se, band_x + 1.96 * se, color=INK_MUTED, alpha=0.16, zorder=0, label="95% confidence band"
)

# Perfect-fit reference diagonal (neutral structural line)
ax.plot([0, 1], [0, 1], color=INK, linewidth=1.6, linestyle="--", zorder=1, label="Perfect fit")

# Empirical vs. theoretical cumulative probabilities
ax.scatter(
    theoretical_cdf,
    empirical_cdf,
    s=60,
    color=BRAND,
    alpha=0.8,
    edgecolors=PAGE_BG,
    linewidth=0.6,
    zorder=3,
    label=f"Sample (n={sample_size})",
)

# Style
ax.set_xlabel(f"Theoretical Cumulative Probability ({df[DISTRIBUTION].iloc[0]})", fontsize=10, color=INK)
ax.set_ylabel("Empirical Cumulative Probability", fontsize=10, color=INK)
ax.set_title("pp-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.xaxis.set_major_locator(mticker.MultipleLocator(0.2))
ax.yaxis.set_major_locator(mticker.MultipleLocator(0.2))
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.02, 1.02)
ax.set_aspect("equal")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
    ax.spines[s].set_linewidth(0.8)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# Legend
leg = ax.legend(fontsize=8, loc="lower right", framealpha=0.95)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

fig.subplots_adjust(left=0.11, right=0.97, top=0.93, bottom=0.09)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
