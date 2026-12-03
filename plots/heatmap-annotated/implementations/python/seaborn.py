""" anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Global theme — idiomatic seaborn styling rather than per-artist overrides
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

# Imprint diverging colormap — correlations have a meaningful zero midpoint
imprint_div = LinearSegmentedColormap.from_list("imprint_div", ["#AE3030", PAGE_BG, "#4467A3"])

# Columns: set these to your table's labels
ASSET_X = "Asset class"  # role: x
ASSET_Y = "Asset class"  # role: y
CORRELATION = "Correlation"  # role: value

# Data: replace this block with your own square matrix, for example df = pd.read_csv("corr.csv", index_col=0)
assets = ["Stocks", "Bonds", "Gold", "Real Estate", "Crypto", "Commodities", "Cash"]
upper = {
    ("Stocks", "Bonds"): -0.25,
    ("Stocks", "Gold"): 0.10,
    ("Stocks", "Real Estate"): 0.55,
    ("Stocks", "Crypto"): 0.65,
    ("Stocks", "Commodities"): 0.40,
    ("Stocks", "Cash"): 0.05,
    ("Bonds", "Gold"): 0.35,
    ("Bonds", "Real Estate"): 0.20,
    ("Bonds", "Crypto"): -0.15,
    ("Bonds", "Commodities"): 0.15,
    ("Bonds", "Cash"): 0.60,
    ("Gold", "Real Estate"): 0.10,
    ("Gold", "Crypto"): 0.30,
    ("Gold", "Commodities"): 0.50,
    ("Gold", "Cash"): 0.25,
    ("Real Estate", "Crypto"): 0.35,
    ("Real Estate", "Commodities"): 0.30,
    ("Real Estate", "Cash"): -0.10,
    ("Crypto", "Commodities"): 0.45,
    ("Crypto", "Cash"): -0.20,
    ("Commodities", "Cash"): 0.05,
}
matrix = pd.DataFrame(np.eye(len(assets)), index=assets, columns=assets)
for (row, col), value in upper.items():
    matrix.loc[row, col] = value
    matrix.loc[col, row] = value
df = matrix.copy()

# Plot - Square format (6x6 in @ 400 dpi = 2400x2400 px, canonical square canvas)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

# Use seaborn's heatmap with annotations and the Imprint diverging colormap
sns.heatmap(
    df,
    annot=True,
    fmt=".2f",
    cmap=imprint_div,
    center=0,
    vmin=-1,
    vmax=1,
    square=True,
    linewidths=0.6,
    linecolor=PAGE_BG,
    cbar_kws={"shrink": 0.6, "pad": 0.03, "aspect": 24, "label": CORRELATION, "ticks": [-1, -0.5, 0, 0.5, 1]},
    annot_kws={"size": 11, "weight": "bold"},
    ax=ax,
)

# Highlight the strongest off-diagonal correlation for visual hierarchy
off_diag = df.abs().to_numpy().copy()
np.fill_diagonal(off_diag, 0)
peak_i, peak_j = np.unravel_index(np.argmax(off_diag), off_diag.shape)
for i, j in {(peak_i, peak_j), (peak_j, peak_i)}:
    ax.add_patch(plt.Rectangle((j, i), 1, 1, fill=False, edgecolor=INK, linewidth=2.5))

# Style
ax.set_title("heatmap-annotated · python · seaborn · anyplot.ai", fontsize=10, pad=16, weight="bold", color=INK)
ax.set_xlabel(ASSET_X, fontsize=12, color=INK)
ax.set_ylabel(ASSET_Y, fontsize=12, color=INK)
ax.tick_params(axis="both", labelsize=10, colors=INK_SOFT)

# Enclosed heatmap grid — keep all four spines, styled thin and theme-adaptive
for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_edgecolor(INK_SOFT)
    spine.set_linewidth(0.8)

# Rotate x-axis labels for better readability
plt.xticks(rotation=45, ha="right")
plt.yticks(rotation=0)

# Adjust colorbar label size and colors
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=9, colors=INK_SOFT)
cbar.ax.set_ylabel(CORRELATION, fontsize=11, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
