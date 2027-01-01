"""anyplot.ai
boxen-basic: Basic Boxen Plot (Letter-Value Plot)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import PatchCollection
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Library setup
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
    },
)

# Columns: set these to your table's column names
GENE = "Gene"  # role: category
EXPRESSION = "Expression Level (log2)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("expression.csv")
rng = np.random.default_rng(42)
n_per_group = 4000
# log2 expression per gene: TP53 two clusters, BRCA1 right-skewed, MYC widest, EGFR symmetric
draws_by_gene = {
    "TP53": np.concatenate(
        [rng.normal(loc=4.0, scale=0.6, size=n_per_group // 2), rng.normal(loc=7.5, scale=0.7, size=n_per_group // 2)]
    ),
    "BRCA1": rng.gamma(shape=5.0, scale=0.85, size=n_per_group),
    "MYC": 16 * rng.beta(a=5.0, b=3.0, size=n_per_group),
    "EGFR": rng.normal(loc=8.0, scale=1.3, size=n_per_group),
}
df = pd.DataFrame(
    {
        GENE: np.repeat(list(draws_by_gene), n_per_group),
        EXPRESSION: np.clip(np.concatenate(list(draws_by_gene.values())), 0, 16),
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

n_genes = df[GENE].nunique()
sns.boxenplot(
    data=df,
    x=GENE,
    y=EXPRESSION,
    hue=GENE,
    palette=IMPRINT_PALETTE[:n_genes],
    legend=False,
    width=0.7,
    width_method="linear",
    k_depth=6,
    linewidth=0.8,
    linecolor=INK_SOFT,
    line_kws={"linewidth": 2.6, "color": INK},
    flier_kws={"s": 6},
    ax=ax,
)

# Level fills: one tint per nesting level, the same in every gene and in both themes.
# Each box is its gene's Imprint color mixed with white, strongest for the quartile box.
boxes = [c for c in ax.collections if isinstance(c, PatchCollection)]
n_levels = max(len(c.get_paths()) for c in boxes) // 2 + 1
tints = np.linspace(0.0, 0.6, n_levels)  # share of white, index 0 = quartile box
for gene_index, collection in enumerate(boxes):
    n_boxes = len(collection.get_paths())
    depth = n_boxes // 2 - np.minimum(np.arange(n_boxes), n_boxes - 1 - np.arange(n_boxes))
    base = np.array(to_rgb(IMPRINT_PALETTE[gene_index % len(IMPRINT_PALETTE)]))
    collection.set_facecolors([tuple(base * (1 - tints[d]) + tints[d]) for d in depth])

# Styling
ax.set_title("boxen-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.set_xlabel(GENE, fontsize=10, color=INK)
ax.set_ylabel(EXPRESSION, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK_SOFT)

# Remove top and right spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ["left", "bottom"]:
    ax.spines[spine].set_color(INK_SOFT)
    ax.spines[spine].set_linewidth(0.6)

# Legend beside the plot: one neutral swatch per letter-value level, same tints as the boxes
NAMES = ["Quartiles", "Eighths", "Sixteenths", "32nds", "64ths", "128ths", "256ths", "512ths"]
NEUTRAL = np.array(to_rgb("#6B6A63"))
handles = []
for depth in range(n_levels):
    tail = 100 / 2 ** (depth + 2)
    handles.append(
        Patch(
            facecolor=tuple(NEUTRAL * (1 - tints[depth]) + tints[depth]),
            edgecolor=INK_SOFT,
            linewidth=0.8,
            label=f"{NAMES[depth]} ({tail:.3g}–{100 - tail:.4g}%)",
        )
    )
legend = ax.legend(
    handles=handles,
    title="Letter-value levels",
    loc="center left",
    bbox_to_anchor=(1.02, 0.5),
    fontsize=8,
    title_fontsize=9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK,
)
legend.get_title().set_color(INK)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
