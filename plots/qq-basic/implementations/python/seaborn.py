"""anyplot.ai
qq-basic: Basic Q-Q Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set this to your table's column name
SAMPLE = "Sample value"  # role: sample

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Mixture distribution with a right-skewed tail to demonstrate Q-Q deviation
rng = np.random.default_rng(42)
df = pd.DataFrame(
    {SAMPLE: np.concatenate([rng.normal(loc=50, scale=10, size=180), rng.normal(loc=75, scale=5, size=20)])}
)

# Plot: reads only df and the constants above
n = len(df)
sample = df[SAMPLE].to_numpy(dtype=float)

# Theoretical quantiles via Abramowitz & Stegun 26.2.17 rational approximation
p = (np.arange(1, n + 1) - 0.5) / n
t = np.where(p < 0.5, np.sqrt(-2 * np.log(p)), np.sqrt(-2 * np.log(1 - p)))
num = 2.515517 + 0.802853 * t + 0.010328 * t**2
den = 1 + 1.432788 * t + 0.189269 * t**2 + 0.001308 * t**3
theoretical_q = np.where(p < 0.5, -(t - num / den), t - num / den)
sample_q = np.sort((sample - np.nanmean(sample)) / np.nanstd(sample, ddof=1))

# Simulation envelope: many perfectly-normal replicates of size n; seaborn's
# lineplot summarizes their order statistics as a mean line with a 95% percentile interval
n_replicates = 300
sim_rng = np.random.default_rng(0)
replicates = np.sort(sim_rng.standard_normal(size=(n_replicates, n)), axis=1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.lineplot(
    x=np.tile(theoretical_q, n_replicates),
    y=replicates.ravel(),
    ax=ax,
    estimator="mean",
    errorbar=("pi", 95),
    color=INK_SOFT,
    linewidth=1.5,
    linestyle="--",
    label="Normal reference (95% envelope)",
    zorder=1,
)

sns.scatterplot(
    x=theoretical_q,
    y=sample_q,
    ax=ax,
    s=90,
    color=BRAND,
    alpha=0.75,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    label="Sample quantiles",
    zorder=2,
)

# Style
ax.set_xlabel("Theoretical Quantiles", fontsize=10, color=INK)
ax.set_ylabel("Sample Quantiles", fontsize=10, color=INK)
ax.set_title("qq-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.legend(fontsize=8, loc="upper left")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.grid(True, alpha=0.10, linewidth=0.8, color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
