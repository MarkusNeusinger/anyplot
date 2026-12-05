"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


THEME = os.getenv("ANYPLOT_THEME", "light")

PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for marks (colored points on the page), with the theme's own stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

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

VALUE = "y(t)"  # role: value
LAG = "Lag order"  # role: lag
TIME_INDEX = "Time Index"  # role: extra

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv") with the VALUE and LAG columns
np.random.seed(42)
n = 1500
phi = 0.9
noise = np.random.normal(0, 1, n)
values = np.zeros(n)
values[0] = noise[0]
for t in range(1, n):
    values[t] = phi * values[t - 1] + noise[t]

df = pd.DataFrame({VALUE: values, LAG: 1})  # lag order k of the example, any positive integer works

# Plot
k = max(1, min(int(df[LAG].iloc[0]), len(df) // 2))  # keep at least half of the series paired
VALUE_LAGGED = f"y(t+{k})"
pairs = pd.DataFrame({VALUE: df[VALUE].to_numpy()[:-k], VALUE_LAGGED: df[VALUE].to_numpy()[k:]})
pairs[TIME_INDEX] = np.arange(len(pairs))
r = pairs[VALUE].corr(pairs[VALUE_LAGGED])

# Both axes show the same variable: one shared range fitted to the data
lo = min(pairs[VALUE].min(), pairs[VALUE_LAGGED].min())
hi = max(pairs[VALUE].max(), pairs[VALUE_LAGGED].max())
pad = (hi - lo) * 0.04
lims = (lo - pad, hi + pad)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Density contours separate the dense core from the sparse tails
sns.kdeplot(data=pairs, x=VALUE, y=VALUE_LAGGED, levels=4, color=INK_SOFT, linewidths=0.8, alpha=0.45, ax=ax, zorder=1)

# Diagonal reference line (y = x)
ax.plot(lims, lims, color=INK_SOFT, linewidth=1.5, linestyle="--", alpha=0.65, zorder=2)

# Points coloured by time index
norm = plt.Normalize(pairs[TIME_INDEX].min(), pairs[TIME_INDEX].max())
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])

sns.scatterplot(
    data=pairs,
    x=VALUE,
    y=VALUE_LAGGED,
    hue=TIME_INDEX,
    palette=imprint_seq,
    hue_norm=norm,
    s=9,
    alpha=0.5,
    edgecolor="none",
    legend=False,
    ax=ax,
    zorder=3,
)
ax.set_xlim(lims)
ax.set_ylim(lims)

cbar = plt.colorbar(sm, ax=ax, pad=0.02, aspect=28)
cbar.set_label(TIME_INDEX, fontsize=9, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

ax.annotate(
    f"r = {r:.2f}",
    xy=(0.04, 0.95),
    xycoords="axes fraction",
    fontsize=9,
    fontweight="bold",
    color=INK,
    ha="left",
    va="top",
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9, "linewidth": 0.8},
)

ax.set_title("scatter-lag · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(VALUE, fontsize=10, color=INK)
ax.set_ylabel(VALUE_LAGGED, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax)

fig.subplots_adjust(left=0.09, right=0.91, top=0.93, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
