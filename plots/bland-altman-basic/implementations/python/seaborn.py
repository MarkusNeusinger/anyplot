""" anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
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

# Imprint palette: all eight positions in canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # scatter + mean line
ACCENT = IMPRINT_PALETTE[1]  # limits of agreement

# Theme-adaptive chrome, seaborn-native (see prompts/library/seaborn.md)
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
LOA_Z = 1.96  # limits of agreement: mean difference ± 1.96 SD

# Columns: set these to your table's column names
METHOD1 = "Mercury (mmHg)"  # role: method1
METHOD2 = "Oscillometric (mmHg)"  # role: method2

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Simulated blood pressure readings from two sphygmomanometers
np.random.seed(42)
n = 80
reference = np.random.normal(120, 15, n)  # mercury reference device
new_device = reference + np.random.normal(2, 5, n) + 0.02 * (reference - 120)  # small bias, mild proportional error
df = pd.DataFrame({METHOD1: reference, METHOD2: new_device})

# Plot
mean_values = (df[METHOD1] + df[METHOD2]) / 2
differences = df[METHOD1] - df[METHOD2]
mean_diff = differences.mean()
std_diff = differences.std(ddof=1)
upper_loa = mean_diff + LOA_Z * std_diff
lower_loa = mean_diff - LOA_Z * std_diff

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Points: moderate transparency so overlapping pairs read darker
sns.scatterplot(x=mean_values, y=differences, s=100, alpha=0.7, color=BRAND, edgecolor=PAGE_BG, linewidth=0.5, ax=ax)

# Zero-difference reference line
ax.axhline(y=0, color=INK, linewidth=1, linestyle=":", alpha=0.5)

# Mean difference (bias) and limits of agreement
ax.axhline(y=mean_diff, color=BRAND, linewidth=2.5, label=f"Mean difference: {mean_diff:.2f} mmHg")
ax.axhline(
    y=upper_loa, color=ACCENT, linewidth=1.75, linestyle="--", label=f"Upper limit (+{LOA_Z} SD): {upper_loa:.2f} mmHg"
)
ax.axhline(
    y=lower_loa, color=ACCENT, linewidth=1.75, linestyle="--", label=f"Lower limit (-{LOA_Z} SD): {lower_loa:.2f} mmHg"
)

# Pad the y range so the lines and the lowest points keep clear of the frame
y_pad = (differences.max() - differences.min()) * 0.06
ax.set_ylim(min(differences.min(), lower_loa) - y_pad, max(differences.max(), upper_loa) + y_pad)

# Value labels just outside the right edge, one per line
for value, color, weight in [(mean_diff, BRAND, "bold"), (upper_loa, ACCENT, "normal"), (lower_loa, ACCENT, "normal")]:
    ax.annotate(
        f"{value:.1f}",
        xy=(1, value),
        xycoords=("axes fraction", "data"),
        xytext=(6, 0),
        textcoords="offset points",
        fontsize=10,
        color=color,
        fontweight=weight,
        va="center",
        annotation_clip=False,
    )

# Labels and styling
ax.set_xlabel(f"Mean of {METHOD1.split(' (')[0]} and {METHOD2.split(' (')[0]} (mmHg)", fontsize=10)
ax.set_ylabel(f"Difference ({METHOD1.split(' (')[0]} - {METHOD2.split(' (')[0]}) (mmHg)", fontsize=10)
ax.set_title("bland-altman-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.tick_params(axis="both", labelsize=8)
sns.despine(ax=ax)
ax.grid(True, axis="both", alpha=0.15, linewidth=0.8, color=INK)

# Legend below the axes, in one row, so it never covers a point
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=True, framealpha=1.0)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
