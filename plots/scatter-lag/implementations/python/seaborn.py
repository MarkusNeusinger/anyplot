"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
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

# Imprint palette: first categorical position, used for nothing else here
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks stops) for the time index: colored points on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Theme-adaptive chrome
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
VALUE = "Value"  # role: value
LAG = "Lag order"  # role: lag

# Data: replace this block with your own series, for example df = pd.read_csv("series.csv")
# AR(1) series with strong positive autocorrelation (phi=0.9, n=1500), in chronological order
np.random.seed(42)
n = 1500
phi = 0.9
noise = np.random.normal(0, 1, n)
values = np.zeros(n)
values[0] = noise[0]
for t in range(1, n):
    values[t] = phi * values[t - 1] + noise[t]
df = pd.DataFrame({VALUE: values, LAG: 1})

# Plot: reads only df and the constants above
lag = int(df[LAG].iloc[0])
TIME = "Time index"
X_LAG = "y(t)"
Y_LAG = f"y(t+{lag})"
series = df[VALUE].to_numpy()
lagged = pd.DataFrame({X_LAG: series[:-lag], Y_LAG: series[lag:], TIME: np.arange(len(series) - lag)})
r = lagged[X_LAG].corr(lagged[Y_LAG])

# Same range on both axes: they show the same variable
span = np.nanmax(series) - np.nanmin(series)
lo, hi = np.nanmin(series) - 0.04 * span, np.nanmax(series) + 0.04 * span

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Density contours via sns.kdeplot: separate the dense cluster from the sparse outer points
sns.kdeplot(data=lagged, x=X_LAG, y=Y_LAG, levels=4, color=INK_SOFT, linewidths=0.8, alpha=0.45, ax=ax, zorder=1)

# Diagonal reference line (y = x)
ax.plot([lo, hi], [lo, hi], color=INK_SOFT, linewidth=1.5, linestyle="--", alpha=0.65, zorder=2)

# Temporal scatter via sns.scatterplot with continuous hue
norm = plt.Normalize(lagged[TIME].min(), lagged[TIME].max())
sm = plt.cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])

sns.scatterplot(
    data=lagged,
    x=X_LAG,
    y=Y_LAG,
    hue=TIME,
    palette=imprint_seq,
    hue_norm=norm,
    s=22,
    alpha=0.45,
    edgecolor="none",
    legend=False,
    ax=ax,
    zorder=3,
)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)

# Colorbar for temporal structure
cbar = plt.colorbar(sm, ax=ax, pad=0.02, aspect=28)
cbar.set_label(TIME, fontsize=9, color=INK_SOFT)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Correlation coefficient annotation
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
ax.set_xlabel(X_LAG, fontsize=10, color=INK)
ax.set_ylabel(Y_LAG, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax)

fig.subplots_adjust(left=0.09, right=0.91, top=0.93, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
