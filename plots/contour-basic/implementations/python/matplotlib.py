"""anyplot.ai
contour-basic: Basic Contour Plot
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for single-polarity elevation data (fields stops: colored cells fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
LEVEL_STEP = 50  # elevation step between isolines
MAJOR_EVERY = 4  # every 4th isoline is labeled

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# Simulated topographic elevation of a 20 x 10 km mountain range with two summits
gx, gy = np.meshgrid(np.linspace(0, 20, 120), np.linspace(0, 10, 60))
df = pd.DataFrame(
    {
        EAST: gx.ravel(),
        NORTH: gy.ravel(),
        ELEVATION: (
            900 * np.exp(-((gx - 16) ** 2 + (gy - 7.5) ** 2) / 5.0)
            + 500 * np.exp(-((gx - 5) ** 2 + (gy - 3) ** 2) / 4.0)
            - 100 * np.exp(-((gx - 10) ** 2 + (gy - 5) ** 2) / 10.0)
            + 320
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
grid = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION)
X, Y = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
Z = grid.to_numpy()

levels = np.arange(
    np.floor(df[ELEVATION].min() / LEVEL_STEP) * LEVEL_STEP, df[ELEVATION].max() + LEVEL_STEP, LEVEL_STEP
)
major_levels = levels[::MAJOR_EVERY]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

filled = ax.contourf(X, Y, Z, levels=levels, cmap=imprint_seq)
ax.contour(X, Y, Z, levels=levels, colors=INK, linewidths=0.4, alpha=0.30)
major = ax.contour(X, Y, Z, levels=major_levels, colors=INK, linewidths=0.8, alpha=0.65)
ax.clabel(major, inline=True, fontsize=8, fmt="%d m", inline_spacing=5)

# Colorbar
cbar = fig.colorbar(filled, ax=ax, shrink=0.88, aspect=30, pad=0.025)
cbar.set_label(ELEVATION, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Style
ax.set_xlabel(EAST, fontsize=10, color=INK)
ax.set_ylabel(NORTH, fontsize=10, color=INK)
ax.set_title("contour-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

fig.subplots_adjust(left=0.07, right=0.84, top=0.93, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
