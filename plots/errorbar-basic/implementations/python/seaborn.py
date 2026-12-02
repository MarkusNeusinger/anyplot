"""anyplot.ai
errorbar-basic: Basic Error Bar Plot
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the first position carries the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Columns: set these to your table's column names
DOSE = "Dose group"  # role: x
REDUCTION = "Mean symptom reduction (%)"  # role: y
SD = "Standard deviation (%)"  # role: error

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
# Clinical trial: mean symptom reduction (%) and its standard deviation by dose group
df = pd.DataFrame(
    {
        DOSE: ["Control", "Placebo", "10 mg", "25 mg", "50 mg", "100 mg"],
        REDUCTION: [45.2, 46.8, 52.3, 57.4, 61.3, 58.9],
        SD: [4.5, 5.1, 6.2, 4.9, 5.8, 7.1],
    }
)

# Plot: reads only df and the constants above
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
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Mean per group with a ±1 SD error bar, caps at both ends, marker drawn on top
ax.errorbar(
    df[DOSE],
    df[REDUCTION],
    yerr=df[SD],
    fmt="o",
    color=BRAND,
    markersize=9,
    markeredgecolor=PAGE_BG,
    markeredgewidth=1.2,
    elinewidth=2.0,
    capsize=8,
    capthick=2.0,
    zorder=3,
)

ax.set_title("errorbar-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.set_xlabel(DOSE, fontsize=10)
ax.set_ylabel(f"{REDUCTION} ± 1 SD", fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.xaxis.grid(False)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
