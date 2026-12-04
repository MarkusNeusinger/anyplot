""" anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns
DOSE = "Dose Group"  # role: x
REDUCTION = "Symptom Reduction (%)"  # role: y

# Data: clinical trial, symptom reduction (%) by dose group (n=30 per group)
np.random.seed(42)
categories = ["Control", "Placebo", "10 mg", "25 mg", "50 mg", "100 mg"]
means = [45.2, 46.8, 52.3, 57.4, 61.3, 58.9]
stds = [4.5, 5.1, 6.2, 4.9, 5.8, 7.1]
n_per_group = 30

df = pd.DataFrame(
    [
        {DOSE: cat, REDUCTION: value}
        for cat, mu, sigma in zip(categories, means, stds, strict=True)
        for value in np.random.normal(mu, sigma, n_per_group)
    ]
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# One marker per group at the sample mean, with a +/- 1 SD whisker and caps drawn through it
sns.pointplot(
    data=df,
    x=DOSE,
    y=REDUCTION,
    errorbar="sd",
    linestyle="none",
    marker="o",
    markersize=9,
    capsize=0.18,
    color=IMPRINT_PALETTE[0],
    err_kws={"linewidth": 2.0},
    ax=ax,
)

ax.set_title("errorbar-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(DOSE, fontsize=10)
ax.set_ylabel(REDUCTION, fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.xaxis.grid(False)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
