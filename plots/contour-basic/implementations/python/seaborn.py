""" anyplot.ai
contour-basic: Basic Contour Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_rgba
from matplotlib.ticker import MaxNLocator, StrMethodFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (fields stops: filled contours cover the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
LEVELS = 12  # about this many evenly stepped levels, shared by the filled bands and the isolines


def wcag_contrast(color_a, color_b):
    """WCAG 2.1 contrast ratio of two colours, to pick the ink that reads on a fill."""
    lums = []
    for color in (color_a, color_b):
        r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(color))
        lums.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return (max(lums) + 0.05) / (min(lums) + 0.05)


# Columns: set these to your table's column names
EASTING = "Easting (km)"  # role: x
NORTHING = "Northing (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own grid, for example df = pd.read_csv("elevation.csv")
# Terrain elevation on a regular 100 x 100 grid (21 km by 12 km): a steep summit in the west, a broad lower
# hill in the east joined to it by a saddle, and a hollow in the south-east, on ground that rises eastward
easting, northing = np.meshgrid(np.linspace(0, 21, 100), np.linspace(0, 12, 100))
elevation = (
    320
    + 10 * easting
    + 800 * np.exp(-((easting - 6.0) ** 2 + (northing - 7.0) ** 2) / (2 * 2.0**2))
    + 520 * np.exp(-((easting - 14.5) ** 2 / (2 * 2.7**2) + (northing - 6.0) ** 2 / (2 * 2.4**2)))
    - 260 * np.exp(-((easting - 17.5) ** 2 + (northing - 2.3) ** 2) / (2 * 1.5**2))
)
df = pd.DataFrame({EASTING: easting.ravel(), NORTHING: northing.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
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
        "axes.linewidth": 0.9,
    },
)

# The grid back from the long table: one row per northing, one column per easting, both ascending
grid = df.pivot_table(index=NORTHING, columns=EASTING, values=ELEVATION)
xs = grid.columns.to_numpy(dtype=float)
ys = grid.index.to_numpy(dtype=float)
zs = grid.to_numpy(dtype=float, na_value=np.nan)

# Evenly stepped levels at round values across the field's range
levels = MaxNLocator(nbins=LEVELS, steps=[1, 2, 2.5, 5, 10]).tick_values(np.nanmin(zs), np.nanmax(zs))
level_format = StrMethodFormatter("{x:,g}")

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Filled bands, then isolines on the band edges in the ink that reads on the ramp at each level
fills = ax.contourf(xs, ys, zs, levels=levels, cmap=imprint_seq)
ramp_at_levels = fills.cmap(fills.norm(levels))
inks = [INK if wcag_contrast(fill, INK) >= wcag_contrast(fill, PAGE_BG) else PAGE_BG for fill in ramp_at_levels]
lines = ax.contour(xs, ys, zs, levels=levels, colors=[to_rgba(ink, 0.45) for ink in inks], linewidths=0.7)
ax.clabel(lines, levels=lines.levels[1::2], inline=True, fontsize=8, fmt=level_format, colors=inks[1::2])

# Colorbar: the field's quantity, ticks at the labelled levels
cbar = fig.colorbar(fills, ax=ax, shrink=0.85, pad=0.02, label=ELEVATION)
cbar.set_ticks(levels[1::2])
cbar.formatter = level_format
cbar.update_ticks()

# Style
ax.set_title("contour-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14)
ax.set_xlabel(EASTING, fontsize=10, color=INK, labelpad=10)
ax.set_ylabel(NORTHING, fontsize=10, color=INK, labelpad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
sns.despine(ax=ax)

# Colorbar chrome (theme-adaptive)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=0)
cbar.ax.yaxis.label.set_color(INK)
cbar.ax.yaxis.label.set_fontsize(9)
cbar.ax.set_facecolor(ELEVATED_BG)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
