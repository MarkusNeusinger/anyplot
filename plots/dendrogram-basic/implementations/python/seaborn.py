"""anyplot.ai
dendrogram-basic: Basic Dendrogram
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
"""

import os

import matplotlib.pyplot as plt
import seaborn as sns
from scipy.cluster.hierarchy import dendrogram, linkage, set_link_color_palette


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — first series always #009E73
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
    },
)

# Constants
N_CLUSTERS = 3  # branches below the cut that separates this many clusters are colored; no cut line is drawn

# Columns: set these to your table's column names
FEATURES = "Measurement (cm)"  # role: features
LABEL = "Sample"  # role: labels

# Data: replace this block with your own table, for example df = pd.read_csv("samples.csv", index_col=LABEL)
iris = sns.load_dataset("iris")
iris = iris.groupby("species", sort=False).sample(10, random_state=42)
iris[LABEL] = iris["species"].str.title() + "-" + (iris.groupby("species", sort=False).cumcount() + 1).astype(str)
df = iris.set_index(LABEL).drop(columns="species")
df.columns = [name.replace("_", " ").capitalize() for name in df.columns]
df.columns.name = FEATURES

# Plot: reads only df and the constants above
Z = linkage(df.to_numpy(), method="ward")
# Cut height between the merge that leaves N_CLUSTERS clusters and the one before it
cut = (Z[-N_CLUSTERS, 2] + Z[-N_CLUSTERS + 1, 2]) / 2
set_link_color_palette(IMPRINT_PALETTE[:N_CLUSTERS])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
dendrogram(
    Z,
    labels=df.index.to_numpy(),
    color_threshold=cut,
    above_threshold_color=INK_SOFT,
    leaf_rotation=90,
    leaf_font_size=9,
    ax=ax,
)
for line in ax.collections:
    line.set_linewidth(2.2)

ax.set_title("dendrogram-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel("Iris sample (species-number)", fontsize=10)
ax.set_ylabel("Ward linkage distance", fontsize=10)
ax.tick_params(axis="y", labelsize=8)
ax.tick_params(axis="x", labelsize=8, length=0)
ax.set_ylim(0, Z[-1, 2] * 1.04)
ax.yaxis.grid(True, color=INK, alpha=0.15, linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
