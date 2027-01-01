""" anyplot.ai
hexbin-basic: Basic Hexbin Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, LogNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored cells filling the plot (fields stops)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
# 35 hexagons across; 12 lattice rows interleave to ~25 visible rows, so hexagons look regular (w/h ~ 0.87)
GRIDSIZE = (35, 12)

# Columns
LONGITUDE = "Longitude (°E)"  # role: x
LATITUDE = "Latitude (°N)"  # role: y

# Data — NYC GPS coordinates for urban traffic hotspot analysis
np.random.seed(42)
n_points = 50000

downtown = np.random.multivariate_normal([-73.985, 40.748], [[0.0001, 0.00005], [0.00005, 0.0001]], n_points // 2)
airport = np.random.multivariate_normal([-73.875, 40.775], [[0.00008, -0.00003], [-0.00003, 0.00008]], n_points // 3)
shopping = np.random.multivariate_normal([-73.965, 40.785], [[0.00004, 0], [0, 0.00006]], n_points // 6)

df = pd.DataFrame(
    {
        LONGITUDE: np.concatenate([downtown[:, 0], airport[:, 0], shopping[:, 0]]),
        LATITUDE: np.concatenate([downtown[:, 1], airport[:, 1], shopping[:, 1]]),
    }
)

# Plot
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

# Hexagons drawn by seaborn's hex jointplot; its marginal axes are dropped (basic variant: hexagons and color bar only)
g = sns.jointplot(
    data=df,
    x=LONGITUDE,
    y=LATITUDE,
    kind="hex",
    height=4.5,
    ratio=8,
    gridsize=GRIDSIZE,
    cmap=imprint_seq,
    mincnt=1,
    norm=LogNorm(),
    edgecolors="none",
)
g.figure.set_dpi(400)
g.figure.set_size_inches(8, 4.5)  # landscape canvas: 3200x1800 px
g.ax_marg_x.remove()
g.ax_marg_y.remove()
fig, ax = g.figure, g.ax_joint
ax.set_position([0.10, 0.13, 0.775, 0.77])
hb = ax.collections[0]

ax.set_xlabel(LONGITUDE, fontsize=10)
ax.set_ylabel(LATITUDE, fontsize=10)
ax.set_title("hexbin-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8)
ax.grid(True, linewidth=0.8)
ax.set_axisbelow(True)
sns.despine(ax=ax)

# Colorbar
cax = fig.add_axes([0.895, 0.13, 0.02, 0.77])
cbar = fig.colorbar(hb, cax=cax)
cbar.set_label("Point count (log scale)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Save
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
