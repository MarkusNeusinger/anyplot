""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp, marks stops: every color keeps 3:1 against the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Columns: set these to your table's column names
MEASURED = "Weighed body mass (kg)"  # role: x
ESTIMATED = "Drone-estimated body mass (kg)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("pup_mass.csv")
np.random.seed(42)
n_pups = 3500
weighed = np.random.normal(38, 7, n_pups).clip(12, 65)
error = np.random.normal(0, 0.05, n_pups)
fringe = np.random.rand(n_pups) < 0.08  # pups lying curled or half hidden in the drone image
error[fringe] = np.random.normal(-0.05, 0.22, fringe.sum())
df = pd.DataFrame({MEASURED: weighed.round(1), ESTIMATED: (weighed * (1 + error)).round(1)})

# Plot: reads only df and the constants above
points = df[[MEASURED, ESTIMATED]].dropna()
xy = points.to_numpy(dtype=float).T
scaled = (xy - xy.mean(axis=1, keepdims=True)) / xy.std(axis=1, keepdims=True)
density = gaussian_kde(scaled)(scaled)
order = np.argsort(density)  # sparse points first, dense core on top
x, y, density = xy[0][order], xy[1][order], density[order]

low, high = np.nanmin(xy), np.nanmax(xy)
pad = (high - low) * 0.04
lims = (low - pad, high + pad)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.plot(lims, lims, color=INK_MUTED, linewidth=1.0, linestyle="--", zorder=1)
ax.annotate(
    "1:1 line",
    xy=(0.97, 0.97),
    xycoords="axes fraction",
    ha="right",
    va="top",
    rotation=45,
    rotation_mode="anchor",
    fontsize=8,
    color=INK_MUTED,
    xytext=(-6, -14),
    textcoords="offset points",
)
sc = ax.scatter(x, y, c=density, cmap=imprint_seq, s=5, linewidths=0, zorder=2)

ax.set_xlim(lims)
ax.set_ylim(lims)
ax.set_aspect("equal")

cbar = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.03)
cbar.set_label("Point density (KDE)", fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.6)

# Style
title = "scatter-density · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(MEASURED, fontsize=10, color=INK)
ax.set_ylabel(ESTIMATED, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK, zorder=0)
ax.set_axisbelow(True)

fig.subplots_adjust(left=0.11, right=0.90, top=0.93, bottom=0.08)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
