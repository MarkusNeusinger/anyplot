""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort, one position per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: dimension_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
groups = ["Setosa", "Versicolor", "Virginica"]
means = [[5.0, 3.4, 1.5, 0.2], [5.9, 2.8, 4.3, 1.3], [6.6, 3.0, 5.5, 2.0]]
spreads = [[0.35, 0.38, 0.17, 0.11], [0.52, 0.31, 0.47, 0.20], [0.64, 0.32, 0.55, 0.27]]
bounds = [(4.3, 7.9), (2.0, 4.4), (1.0, 6.9), (0.1, 2.5)]  # realistic measurement ranges
columns = {
    name: np.concatenate([np.random.normal(means[g][d], spreads[g][d], 50) for g in range(3)]).clip(*bounds[d])
    for d, name in enumerate(DIMENSIONS)
}
df = pd.DataFrame({**columns, SPECIES: np.repeat(groups, 50)})

# Plot: reads only df and the constants above
# Normalize every dimension to [0, 1] so each axis uses the full height
lows, highs = df[DIMENSIONS].min(), df[DIMENSIONS].max()
norm = (df[DIMENSIONS] - lows) / (highs - lows)
species_colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(df[SPECIES].unique())}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One vertical axis line per dimension
x = np.arange(len(DIMENSIONS))
for xi in x:
    ax.axvline(xi, color=INK_SOFT, alpha=0.3, linewidth=0.8, zorder=0)

# One polyline per observation, vectorized as a LineCollection
segments = np.stack([np.tile(x, (len(norm), 1)), norm.to_numpy()], axis=2)
line_colors = df[SPECIES].map(species_colors).to_numpy()
ax.add_collection(LineCollection(segments, colors=line_colors, alpha=0.4, linewidths=2, zorder=2))
ax.set_xlim(x.min() - 0.15, x.max() + 0.15)

# Axis labels with the original range of each dimension
ax.set_xticks(x)
ax.set_xticklabels([f"{name}\n({lows[name]:.1f}-{highs[name]:.1f})" for name in DIMENSIONS], fontsize=8, color=INK_SOFT)
ax.set_ylabel("Normalized Value", fontsize=10, color=INK)
ax.set_title("parallel-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=34)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

legend_handles = [Line2D([0], [0], color=color, linewidth=3, label=name) for name, color in species_colors.items()]
leg = ax.legend(
    handles=legend_handles,
    title=SPECIES,
    fontsize=8,
    title_fontsize=8,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncols=3,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Styling
ax.set_ylim(-0.05, 1.05)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # no bbox_inches='tight'
