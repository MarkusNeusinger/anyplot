""" anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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
midpoint = PAGE_BG
imprint_div = LinearSegmentedColormap.from_list("imprint_div", ["#AE3030", midpoint, "#4467A3"])

# Columns: set these to your table's axis names
X_AXIS = "Laboratory Measurements"  # role: x
Y_AXIS = "Laboratory Measurements"  # role: y
VALUE = "Correlation Coefficient"  # role: value

# Data: replace this block with your own labeled square matrix, for example df = pd.read_csv("corr.csv", index_col=0)
np.random.seed(42)
measurements = ["Temperature", "pH", "Viscosity", "Density", "Turbidity", "Conductivity", "Salinity", "Pressure"]
n = len(measurements)
base = np.random.randn(n, n) * 0.3
matrix = (base + base.T) / 2
np.fill_diagonal(matrix, 1.0)
matrix = np.clip(matrix, -1, 1)
# Realistic scientific correlations
matrix[0, 1] = matrix[1, 0] = -0.68  # Temperature-pH: negative
matrix[0, 2] = matrix[2, 0] = 0.55  # Temperature-Viscosity: positive
matrix[3, 5] = matrix[5, 3] = 0.77  # Density-Conductivity: strong positive
matrix[4, 5] = matrix[5, 4] = -0.62  # Turbidity-Conductivity: negative
matrix[6, 7] = matrix[7, 6] = 0.81  # Salinity-Pressure: strong positive
matrix[1, 4] = matrix[4, 1] = 0.45  # pH-Turbidity: positive
df = pd.DataFrame(matrix, index=measurements, columns=measurements)

# Plot — reads only df and the constants above; square format for a symmetric matrix (see default-style-guide.md "Visual Sizing Defaults")
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

correlation = df.to_numpy()
n_rows, n_cols = correlation.shape
limit = np.nanmax(np.abs(correlation))
im = ax.imshow(correlation, cmap=imprint_div, vmin=-limit, vmax=limit, aspect="equal")

# Colorbar
cbar = ax.figure.colorbar(im, ax=ax, shrink=0.9, aspect=30, pad=0.025)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(VALUE, fontsize=10, labelpad=8, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(1)

# Ticks and category labels
ax.set_xticks(np.arange(n_cols))
ax.set_yticks(np.arange(n_rows))
ax.set_xticklabels(df.columns, fontsize=9, color=INK_SOFT)
ax.set_yticklabels(df.index, fontsize=9, color=INK_SOFT)
plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

# Cell annotations — text color and weight computed from the cell's actual render
# luminance (not a fixed value threshold), so contrast stays correct across the
# full imprint_div range; magnitude scales size/weight to reinforce the strongest
# relationships visually, echoing the color-driven hierarchy.
for i in range(n_rows):
    for j in range(n_cols):
        value = correlation[i, j]
        r, g, b, _ = im.cmap(im.norm(value))
        luminance = 0.299 * r + 0.587 * g + 0.114 * b
        text_color = INK if luminance > 0.5 else CELL_LIGHT_TEXT
        weight = "bold" if abs(value) >= 0.5 * limit else "normal"
        size = 8.5 + 1.5 * abs(value) / limit
        ax.text(j, i, f"{value:.2f}", ha="center", va="center", color=text_color, fontsize=size, fontweight=weight)

# Styling — suptitle centers on the full figure (incl. colorbar), unlike ax.set_title
fig.suptitle("heatmap-annotated · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(X_AXIS, fontsize=10, labelpad=10, color=INK)
ax.set_ylabel(Y_AXIS, fontsize=10, labelpad=10, color=INK)

# Subtle grid between cells
ax.set_xticks(np.arange(n_cols + 1) - 0.5, minor=True)
ax.set_yticks(np.arange(n_rows + 1) - 0.5, minor=True)
ax.grid(which="minor", color=INK_SOFT, linestyle="-", linewidth=1, alpha=0.3)
ax.tick_params(which="minor", bottom=False, left=False)
ax.tick_params(which="major", color=INK_SOFT)
for spine in ax.spines.values():
    spine.set_edgecolor(INK_SOFT)

fig.subplots_adjust(left=0.2, right=0.96, top=0.94, bottom=0.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
