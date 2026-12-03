"""anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: matplotlib 3.11.1 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
CELL_LIGHT_TEXT = "#F0EFE8"  # fixed light-ink chrome value, for contrast on dark cell fills in either theme

# Imprint diverging colormap — correlations have a meaningful zero midpoint
imprint_div = LinearSegmentedColormap.from_list("imprint_div", [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")])

# Column constants
COLUMN = "Measurement (column)"  # role: x
ROW = "Measurement (row)"  # role: y
CORRELATION = "Correlation Coefficient"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("matrix.csv")
# (one row per cell: its column label, its row label and its value)
np.random.seed(42)
measurements = ["Temperature", "pH", "Viscosity", "Density", "Turbidity", "Conductivity", "Salinity", "Pressure"]
base = np.random.randn(8, 8) * 0.3
matrix = (base + base.T) / 2
np.fill_diagonal(matrix, 1.0)
matrix = np.clip(matrix, -1, 1)
# Realistic laboratory correlations (symmetric)
for a, b, r in [(0, 1, -0.68), (0, 2, 0.55), (3, 5, 0.77), (4, 5, -0.62), (6, 7, 0.81), (1, 4, 0.45)]:
    matrix[a, b] = matrix[b, a] = r
df = pd.DataFrame({ROW: np.repeat(measurements, 8), COLUMN: np.tile(measurements, 8), CORRELATION: matrix.ravel()})

# Plot — square format for a symmetric matrix (see default-style-guide.md "Visual Sizing Defaults")
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

table = df.pivot_table(index=ROW, columns=COLUMN, values=CORRELATION, sort=False)
n_rows, n_cols = table.shape
limit = np.nanmax(np.abs(table.to_numpy()))  # symmetric color range, keeps zero at the midpoint
im = ax.imshow(table.to_numpy(), cmap=imprint_div, vmin=-limit, vmax=limit, aspect="equal")

# Colorbar
cbar = ax.figure.colorbar(im, ax=ax, shrink=0.8, aspect=30)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(CORRELATION, fontsize=10, labelpad=10, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(1)

# Ticks and category labels
ax.set_xticks(np.arange(n_cols))
ax.set_yticks(np.arange(n_rows))
ax.set_xticklabels(table.columns, fontsize=9, color=INK_SOFT)
ax.set_yticklabels(table.index, fontsize=9, color=INK_SOFT)
plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

# Cell annotations — text color and weight computed from the cell's actual render
# luminance (not a fixed value threshold), so contrast stays correct across the
# full imprint_div range; magnitude scales size/weight to reinforce the strongest
# relationships visually, echoing the color-driven hierarchy.
for i in range(n_rows):
    for j in range(n_cols):
        value = table.iloc[i, j]
        r, g, b, _ = im.cmap(im.norm(value))
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        text_color = INK if luminance > 0.5 else CELL_LIGHT_TEXT
        weight = "bold" if abs(value) >= 0.5 * limit else "normal"
        size = 9 + 3 * abs(value) / limit
        ax.text(j, i, f"{value:.2f}", ha="center", va="center", color=text_color, fontsize=size, fontweight=weight)

# Styling — suptitle centers on the full figure (incl. colorbar), unlike ax.set_title
fig.suptitle("heatmap-annotated · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(COLUMN, fontsize=10, labelpad=10, color=INK)
ax.set_ylabel(ROW, fontsize=10, labelpad=10, color=INK)

# Subtle grid between cells
ax.set_xticks(np.arange(n_cols + 1) - 0.5, minor=True)
ax.set_yticks(np.arange(n_rows + 1) - 0.5, minor=True)
ax.grid(which="minor", color=INK_SOFT, linestyle="-", linewidth=1, alpha=0.3)
ax.tick_params(which="minor", bottom=False, left=False)

plt.tight_layout(rect=(0, 0, 1, 0.96))
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
