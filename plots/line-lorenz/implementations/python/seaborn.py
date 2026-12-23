""" anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MultipleLocator, PercentFormatter


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per station in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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

# Columns: set these to your table's column names
STATION = "Weather station"  # role: group
WET_DAY_SHARE = "Cumulative share of wet days, driest first"  # role: population_share
RAIN_SHARE = "Cumulative share of annual rainfall"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("rainfall_shares.csv")
# Daily rainfall (mm) on the wet days of one year at three invented stations; a smaller
# gamma shape means a few downpours deliver most of the year's rain.
np.random.seed(42)
stations = {
    "Skerrin Head (maritime)": (2.2, 6.0, 80),
    "Varrow Plateau (continental)": (0.9, 9.0, 60),
    "Tamsel Bay (monsoon coast)": (0.45, 30.0, 50),
}
frames = []
for name, (shape, scale, wet_days) in stations.items():
    rain_mm = np.sort(np.random.gamma(shape, scale, wet_days))
    frames.append(
        pd.DataFrame(
            {
                STATION: name,
                WET_DAY_SHARE: np.linspace(0, 1, wet_days + 1),
                RAIN_SHARE: np.concatenate([[0.0], np.cumsum(rain_mm) / rain_mm.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[STATION].dropna().unique()
colors = {station: IMPRINT_PALETTE[i] for i, station in enumerate(groups)}
gini = {}
for station, curve in df.groupby(STATION, sort=False):
    curve = curve.dropna(subset=[WET_DAY_SHARE, RAIN_SHARE]).sort_values(WET_DAY_SHARE)
    gini[station] = 1 - 2 * np.trapezoid(curve[RAIN_SHARE], curve[WET_DAY_SHARE])
labels = {station: f"{station}   Gini {gini[station]:.2f}" for station in groups}
plot_df = df.copy()
plot_df[STATION] = df[STATION].map(labels)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

# Line of equality
ax.plot([0, 1], [0, 1], color=INK_SOFT, linewidth=1.6, linestyle=(0, (5, 3)), label="Line of equality", zorder=1)

# Gap between each curve and the diagonal, shaded in the curve's color: going outward from
# the diagonal, each curve shades only the band up to its less unequal neighbour, so the
# translucent fills never stack and every band reads in its own curve's hue
grid = np.unique(df[WET_DAY_SHARE].dropna().to_numpy())
inner = grid
for station in sorted(groups, key=gini.get):
    curve = df[df[STATION] == station].dropna(subset=[WET_DAY_SHARE, RAIN_SHARE]).sort_values(WET_DAY_SHARE)
    outer = np.interp(grid, curve[WET_DAY_SHARE], curve[RAIN_SHARE])
    ax.fill_between(grid, outer, inner, color=colors[station], alpha=0.25, linewidth=0)
    inner = outer

sns.lineplot(
    data=plot_df,
    x=WET_DAY_SHARE,
    y=RAIN_SHARE,
    hue=STATION,
    hue_order=[labels[s] for s in groups],
    palette=[colors[s] for s in groups],
    estimator=None,
    sort=True,
    linewidth=2.6,
    ax=ax,
    zorder=3,
)

# Style
ax.set_title("line-lorenz · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(WET_DAY_SHARE, fontsize=10, color=INK)
ax.set_ylabel(RAIN_SHARE, fontsize=10, color=INK)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_aspect("equal")
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(MultipleLocator(0.2))
    axis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
ax.tick_params(axis="both", labelsize=8, length=0, pad=6)
ax.grid(True, linewidth=0.6)
sns.despine(ax=ax)

handles, legend_labels = ax.get_legend_handles_labels()
order = legend_labels[1:] + legend_labels[:1]
ax.legend(
    [handles[legend_labels.index(label)] for label in order],
    order,
    title=STATION,
    title_fontsize=8,
    fontsize=8,
    loc="upper left",
    frameon=True,
    framealpha=1.0,
    borderpad=0.8,
    handlelength=2.4,
)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
