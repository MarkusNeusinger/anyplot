"""anyplot.ai
contour-density: Density Contour Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
SCATTER_COLOR = "#4A4A44" if THEME == "light" else "#9A9A94"

# Imprint sequential ramp for filled areas (fields), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
LEVELS = 10  # number of density bands

# Columns: set these to your table's column names
X = "Wing length (mm)"  # role: x
Y = "Body mass (g)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
rng = np.random.default_rng(42)
males = rng.multivariate_normal([101.0, 26.0], [[6.0, 1.2], [1.2, 2.0]], 250)
females = rng.multivariate_normal([91.0, 19.5], [[6.0, 1.0], [1.0, 1.6]], 250)
df = pd.DataFrame(np.vstack([males, females]), columns=[X, Y])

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
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Filled density bands with a color bar showing which way density rises
sns.kdeplot(
    data=df,
    x=X,
    y=Y,
    ax=ax,
    levels=LEVELS,
    fill=True,
    cmap=imprint_seq,
    alpha=1.0,
    cbar=True,
    cbar_kws={"label": "Share of the peak density"},
)

# Contour lines on the same levels
sns.kdeplot(data=df, x=X, y=Y, ax=ax, levels=LEVELS, color=INK_SOFT, linewidths=0.6, alpha=0.7)

# Faint scatter overlay at the exact values
ax.scatter(df[X], df[Y], s=4, color=SCATTER_COLOR, alpha=0.3, edgecolors="none")

# Colorbar chrome: ticks in percent of the peak density (same Scott bandwidth as seaborn)
cbar = fig.axes[-1]
cbar.set_ylabel("Share of the peak density", fontsize=10, color=INK)
kde = gaussian_kde(df[[X, Y]].dropna().to_numpy().T)
gx, gy = np.meshgrid(np.linspace(df[X].min(), df[X].max(), 200), np.linspace(df[Y].min(), df[Y].max(), 200))
peak = kde(np.vstack([gx.ravel(), gy.ravel()])).max()
low, high = cbar.get_ylim()
shares = [s for s in (0.1, 0.25, 0.5, 0.75, 0.9) if low <= s * peak <= high]
cbar.set_yticks([s * peak for s in shares], labels=[f"{s:.0%}" for s in shares])
cbar.tick_params(labelsize=8, colors=INK_SOFT, length=0)
for spine in cbar.spines.values():
    spine.set_visible(False)

# Style
ax.set_title("contour-density · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.set_xlabel(X, fontsize=10, color=INK)
ax.set_ylabel(Y, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax)
ax.spines["left"].set_linewidth(0.8)
ax.spines["bottom"].set_linewidth(0.8)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)

fig.subplots_adjust(left=0.08, right=0.94, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
