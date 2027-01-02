""" anyplot.ai
contour-basic: Basic Contour Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patheffects import withStroke


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (filled contours), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
LEVEL_COUNT = 22  # about this many isolines across the data range, on a round step
MAJOR_EVERY = 4  # every 4th isoline is a labelled major line

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
# Simulated topographic elevation of a 20 x 10 km mountain range on a 120 x 60 grid
xs, ys = np.meshgrid(np.linspace(0, 20, 120), np.linspace(0, 10, 60))
df = pd.DataFrame(
    {
        EAST: xs.ravel(),
        NORTH: ys.ravel(),
        ELEVATION: (
            900 * np.exp(-((xs - 16) ** 2 + (ys - 7.5) ** 2) / 5.0)
            + 500 * np.exp(-((xs - 5) ** 2 + (ys - 3) ** 2) / 4.0)
            - 100 * np.exp(-((xs - 10) ** 2 + (ys - 5) ** 2) / 10.0)
            + 320
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
grid = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION)
X, Y = np.meshgrid(grid.columns.to_numpy(), grid.index.to_numpy())
Z = grid.to_numpy()

raw_step = np.ptp(Z[np.isfinite(Z)]) / LEVEL_COUNT
magnitude = 10 ** np.floor(np.log10(raw_step))
step = magnitude * min((1, 2, 5, 10), key=lambda m: abs(m - raw_step / magnitude))
lo = np.floor(np.nanmin(Z) / step) * step
hi = np.ceil(np.nanmax(Z) / step) * step
levels = lo + step * np.arange(round((hi - lo) / step) + 1)
major_levels = levels[(np.arange(len(levels)) % MAJOR_EVERY == 0) & (levels > lo)]

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
# Equal scale: the map is 2580 px wide for 20 km, so 1 km is 129 px in both directions;
# the color bar is as tall as the map and sits beside it
map_w = 2580 / 3200
map_h = map_w * (3200 / 1800) * np.ptp(Y) / np.ptp(X)
map_bottom = (1 - map_h) / 2 - 0.01
ax = fig.add_axes([200 / 3200, map_bottom, map_w, map_h], facecolor=PAGE_BG)
cax = fig.add_axes([(200 + 2580 + 80) / 3200, map_bottom, 60 / 3200, map_h])

filled = ax.contourf(X, Y, Z, levels=levels, cmap=imprint_seq)
ax.contour(X, Y, Z, levels=levels, colors=INK, linewidths=0.4, alpha=0.30)
major = ax.contour(X, Y, Z, levels=major_levels, colors=INK, linewidths=0.8)

# Spread the labels along the lines: each level gets a different fraction of its longest
# line, kept away from the plot edge so no label is cut off
x_pad = 0.08 * np.ptp(X)
y_pad = 0.12 * np.ptp(Y)
label_spots = []
for i, segments in enumerate(major.allsegs):
    if not segments:
        continue
    line = max(segments, key=len)
    inside = (
        (line[:, 0] > X.min() + x_pad)
        & (line[:, 0] < X.max() - x_pad)
        & (line[:, 1] > Y.min() + y_pad)
        & (line[:, 1] < Y.max() - y_pad)
    )
    line = line[inside]
    if len(line):
        label_spots.append(line[int(len(line) * ((0.2 + 0.31 * i) % 1))])
labels = ax.clabel(major, inline=True, fontsize=8, fmt="%d m", inline_spacing=5, manual=label_spots)
# A page-colored halo keeps each label readable on the darkest and lightest fills of the ramp
for label in labels:
    label.set_path_effects([withStroke(linewidth=2.2, foreground=PAGE_BG)])

# Colorbar
cbar = fig.colorbar(filled, cax=cax)
cbar.set_label(ELEVATION, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Style
ax.set_xlabel(EAST, fontsize=10, color=INK)
ax.set_ylabel(NORTH, fontsize=10, color=INK)
ax.set_title("contour-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_xlim(X.min(), X.max())
ax.set_ylim(Y.min(), Y.max())
ax.set_aspect("equal")
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
