"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (full list, canonical order); all ridges share position 1
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PEAK_HEIGHT = 2.7  # height of the tallest ridge, in baseline spacings

AGE_BAND = "Age band"  # role: group
STEPS = "Steps per day (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("steps.csv")
rng = np.random.default_rng(42)
age_bands = ["18 to 24", "25 to 34", "35 to 44", "45 to 54", "55 to 64", "65 to 74", "75 to 84", "85 and over"]
adults = [240, 230, 215, 200, 170, 110, 105, 80]  # 1,350 adults in total
medians = np.linspace(9, 3, len(age_bands))
spreads = np.linspace(3.5, 1.5, len(age_bands))
# Right-skewed lognormal draws with the given median and spread (standard deviation)
sigmas = np.sqrt(np.log(1 + (spreads / medians) ** 2))
df = pd.DataFrame(
    {
        AGE_BAND: np.repeat(age_bands, adults),
        STEPS: np.concatenate(
            [rng.lognormal(np.log(m), sg, n) for m, sg, n in zip(medians, sigmas, adults, strict=True)]
        ),
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

groups = list(df.groupby(AGE_BAND, sort=False))
n_groups = len(groups)
x_min, x_max = 0, df[STEPS].max() * 1.03
x_range = np.linspace(x_min, x_max, 600)

# One density scale for all ridges: the tallest rises PEAK_HEIGHT baseline spacings
densities = [stats.gaussian_kde(rows[STEPS].dropna())(x_range) for _, rows in groups]
heights = [d * PEAK_HEIGHT / max(d.max() for d in densities) for d in densities]

# The first band is the bottom ridge; ridges higher up are drawn first so each lower ridge sits in front
for i in reversed(range(n_groups)):
    ax.fill_between(
        x_range, i, i + heights[i], color=IMPRINT[0], edgecolor=PAGE_BG, linewidth=0.8, zorder=2 + (n_groups - i)
    )
    ax.plot(x_range, np.full_like(x_range, i), color=INK_SOFT, linewidth=0.6, alpha=0.4, zorder=20)

# Group labels at each ridge baseline
ax.set_yticks(range(n_groups))
ax.set_yticklabels([band for band, _ in groups], fontsize=8, color=INK_SOFT)
ax.set_ylim(-0.1, max(i + h.max() for i, h in enumerate(heights)) * 1.03)

# Style
ax.set_xlabel(STEPS, fontsize=10, color=INK)
ax.set_ylabel(AGE_BAND, fontsize=10, color=INK)
ax.set_title("ridgeline-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.tick_params(axis="y", length=0)
ax.set_xlim(x_min, x_max)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(INK_SOFT)

ax.grid(True, axis="x", alpha=0.15, color=INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
