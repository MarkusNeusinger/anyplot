"""anyplot.ai
histogram-kde: Histogram with KDE Overlay
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series always #009E73
HISTOGRAM_COLOR = "#009E73"  # brand green
KDE_COLOR = "#C475FD"  # lavender (Imprint position 2)

# Configure seaborn theme with theme-adaptive colors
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
        "grid.alpha": 0.18,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Column constants
VALUES = "Test Score (%)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
# Mix of different student performance patterns
scores = np.concatenate(
    [
        np.random.normal(72, 8, 300),  # Most students in 60-85 range
        np.random.normal(92, 5, 80),  # High-performing students
        np.random.normal(45, 10, 40),  # Struggling students
    ]
)
scores = np.clip(scores, 0, 100)  # Bound to valid range
np.random.shuffle(scores)
df = pd.DataFrame({VALUES: scores})

# Plot — canvas locked to figsize x dpi = 3200x1800, see prompts/library/seaborn.md
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Histogram with semi-transparent bars
sns.histplot(
    data=df,
    x=VALUES,
    bins=26,
    kde=False,
    stat="density",
    alpha=0.5,
    color=HISTOGRAM_COLOR,
    edgecolor=PAGE_BG,
    linewidth=0.8,
    ax=ax,
    label="Histogram",
)

# Rug plot surfaces the individual observations beneath the histogram
sns.rugplot(data=df, x=VALUES, color=HISTOGRAM_COLOR, alpha=0.3, height=0.03, ax=ax)

# KDE overlay for smooth density curve
sns.kdeplot(data=df, x=VALUES, color=KDE_COLOR, linewidth=3, ax=ax, label="KDE")

# Style
ax.set_xlabel(VALUES, fontsize=10, color=INK)
ax.set_ylabel("Density", fontsize=10, color=INK)
ax.set_title("histogram-kde · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

# Trimmed, offset spines — idiomatic seaborn polish beyond the plain L-frame
sns.despine(ax=ax, offset=6, trim=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

# Subtle grid
ax.yaxis.grid(True, alpha=0.18, linewidth=0.8, linestyle="-", color=INK)

# Legend — explicit handles so Histogram (primary, first-drawn series) lists above KDE
legend_handles = [
    mpatches.Patch(facecolor=HISTOGRAM_COLOR, alpha=0.5, edgecolor=PAGE_BG, label="Histogram"),
    Line2D([0], [0], color=KDE_COLOR, linewidth=3, label="KDE"),
]
ax.legend(
    handles=legend_handles,
    frameon=True,
    fancybox=False,
    fontsize=8,
    framealpha=0.95,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
)

plt.tight_layout()
output_dir = os.path.dirname(os.path.abspath(__file__))
plt.savefig(os.path.join(output_dir, f"plot-{THEME}.png"), dpi=400, facecolor=PAGE_BG)
