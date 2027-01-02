"""anyplot.ai
ternary-density: Ternary Density Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential colormap (fields stops of each theme): the density colors the whole triangle
FIELD_STOPS = (
    [(0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1, "#351E45")]
    if THEME == "light"
    else [(0, "#404C02"), (0.487, "#009E73"), (1, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", FIELD_STOPS)

sns.set_theme(style="ticks", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
GRID_STEP = 0.1  # ternary grid every 10 %

# Columns: set these to your table's column names
SAND = "Sand (%)"  # role: component_a
SILT = "Silt (%)"  # role: component_b
CLAY = "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
rng = np.random.default_rng(42)

# Cluster 1: sandy soils
sand1 = rng.beta(5, 2, 200) * 70 + 25
silt1 = rng.beta(2, 3, 200) * (100 - sand1) * 0.6
clay1 = 100 - sand1 - silt1

# Cluster 2: silty soils
silt2 = rng.beta(5, 2, 150) * 60 + 30
sand2 = rng.beta(2, 3, 150) * (100 - silt2) * 0.5
clay2 = 100 - sand2 - silt2

# Cluster 3: clay-rich soils
clay3 = rng.beta(4, 2, 150) * 50 + 30
sand3 = rng.beta(2, 3, 150) * (100 - clay3) * 0.4
silt3 = 100 - clay3 - sand3

df = pd.DataFrame(
    {
        SAND: np.concatenate([sand1, sand2, sand3]),
        SILT: np.concatenate([silt1, silt2, silt3]),
        CLAY: np.concatenate([clay1, clay2, clay3]),
    }
)

# Plot: reads only df and the constants above
H = np.sqrt(3) / 2  # height of the unit equilateral triangle
vertices = np.array([[0, 0], [1, 0], [0.5, H]])

# Ternary to Cartesian: first component bottom-left, second bottom-right, third top
shares = df[[SAND, SILT, CLAY]].dropna().pipe(lambda t: t.div(t.sum(axis=1), axis=0))
x = shares[SILT] + 0.5 * shares[CLAY]
y = H * shares[CLAY]

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_position([0.01, 0.06, 0.87, 0.84])
triangle_clip = Polygon(vertices, transform=ax.transData)

# Base of the lowest density color, so the whole triangle is filled up to its corners
base = Polygon(vertices, facecolor=imprint_seq(0.0), edgecolor="none", zorder=2)
ax.add_patch(base)

# KDE density fill, opaque and clipped to the triangle
sns.kdeplot(x=x, y=y, fill=True, cmap=imprint_seq, levels=20, alpha=1, ax=ax, thresh=0, cut=4, zorder=5)
for collection in ax.collections:
    collection.set_clip_path(triangle_clip)

# Contour lines of the same density surface
n_fill = len(ax.collections)
sns.kdeplot(x=x, y=y, levels=10, color=INK, linewidths=0.9, alpha=0.8, ax=ax, zorder=6)
for collection in ax.collections[n_fill:]:
    collection.set_clip_path(triangle_clip)

# Ternary grid on top of the density: three families parallel to the sides.
# A page-colored halo under a thin ink line keeps it visible on light and dark fills.
for frac in np.arange(GRID_STEP, 1 - GRID_STEP / 2, GRID_STEP):
    lines = [
        ([0.5 * frac, 1 - 0.5 * frac], [H * frac, H * frac]),
        ([frac, 0.5 * (1 + frac)], [0, H * (1 - frac)]),
        ([1 - frac, 0.5 * (1 - frac)], [0, H * (1 - frac)]),
    ]
    for gx_, gy_ in lines:
        ax.plot(gx_, gy_, color=PAGE_BG, alpha=0.45, linewidth=0.8, zorder=7)
        ax.plot(gx_, gy_, color=INK_SOFT, alpha=0.7, linewidth=0.3, zorder=8)

# Triangle boundary
ax.add_patch(Polygon(vertices, fill=False, edgecolor=INK, linewidth=1.6, zorder=15))

# Colorbar: relative density
cax = fig.add_axes([0.865, 0.33, 0.02, 0.34])
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=Normalize(vmin=0, vmax=1))
sm.set_array([])
cbar = fig.colorbar(sm, cax=cax)
cax.set_title("Relative\nDensity", fontsize=9, color=INK, pad=6)
cbar.set_ticks([0, 0.5, 1.0])
cbar.ax.set_yticklabels(["Low", "Medium", "High"])
cbar.ax.tick_params(colors=INK_SOFT, labelsize=8)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.8)

# Vertex labels from the column names
ax.text(-0.02, -0.07, SAND, ha="left", va="top", fontsize=12, fontweight="bold", color=INK)
ax.text(1.02, -0.07, SILT, ha="right", va="top", fontsize=12, fontweight="bold", color=INK)
ax.text(0.5, H + 0.05, CLAY, ha="center", va="bottom", fontsize=12, fontweight="bold", color=INK)

# Percentage tick labels along each edge
for frac in np.arange(2 * GRID_STEP, 1 - GRID_STEP / 2, 2 * GRID_STEP):
    label = f"{round(frac * 100)}"
    ax.text(frac, -0.025, label, ha="center", va="top", fontsize=8, color=INK_SOFT)
    # left side: sand share, 100 at the Sand corner falling to 0 at the top
    ax.text(
        0.5 * frac - 0.025, H * frac, f"{round((1 - frac) * 100)}", ha="right", va="center", fontsize=8, color=INK_SOFT
    )
    # right side: clay share, rising with height
    ax.text(1 - 0.5 * frac + 0.025, H * frac, label, ha="left", va="center", fontsize=8, color=INK_SOFT)

# Style
ax.set_title(
    "Soil Composition · ternary-density · python · seaborn · anyplot.ai",
    fontsize=10.5,
    fontweight="medium",
    color=INK,
    pad=16,
)
ax.set_xlim(-0.05, 1.05)
ax.set_ylim(-0.09, H + 0.07)
ax.set_aspect("equal")
ax.axis("off")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
