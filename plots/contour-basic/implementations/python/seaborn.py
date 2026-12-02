"""anyplot.ai
contour-basic: Basic Contour Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (fields stops: filled cells cover the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
WIND = "Wind Speed (m/s)"  # role: x
PRESSURE = "Barometric Pressure (hPa)"  # role: y
DENSITY = "Reading Density"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("readings.csv")
# Weather-station readings across two synoptic regimes (a cold front and a warm front)
rng = np.random.default_rng(42)
cold_front = rng.multivariate_normal(mean=[4.8, 1021.5], cov=[[3.2, -1.3], [-1.3, 7.8]], size=1500)
warm_front = rng.multivariate_normal(mean=[11.6, 1013.2], cov=[[6.0, 2.0], [2.0, 5.0]], size=900)
samples = np.vstack([cold_front, warm_front])
samples = samples[samples[:, 0] > 0]  # wind speed is never negative
df = pd.DataFrame(samples, columns=[WIND, PRESSURE])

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
        "axes.axisbelow": True,
    },
)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Density field on a regular grid: one KDE estimate shared by the fills and the isolines
valid = df[[WIND, PRESSURE]].dropna()
x_vals = valid[WIND].to_numpy()
y_vals = valid[PRESSURE].to_numpy()
kde = gaussian_kde(np.vstack([x_vals, y_vals]))
x_grid = np.linspace(0, x_vals.max(), 120)
y_grid = np.linspace(y_vals.min(), y_vals.max(), 120)
XX, YY = np.meshgrid(x_grid, y_grid)
ZZ = kde(np.vstack([XX.ravel(), YY.ravel()])).reshape(XX.shape)

# Evenly stepped, round density levels shared by fills, colorbar ticks and isolines
step = float(f"{ZZ.max() / 9:.0e}")  # about nine bands, rounded to one significant digit
levels = np.arange(step, ZZ.max() + step, step)
filled = ax.contourf(XX, YY, ZZ, levels=levels, cmap=imprint_seq, extend="neither")
cs = ax.contour(XX, YY, ZZ, levels=levels, colors=[to_rgba(INK, 0.4)], linewidths=0.7)
ax.clabel(cs, levels=levels[1::3], inline=True, fontsize=8, fmt="%.3f", colors=INK)
cbar = fig.colorbar(filled, ax=ax, shrink=0.85, pad=0.02, label=DENSITY, ticks=levels[::2])
ax.set_xlim(x_grid[0], x_grid[-1])
ax.set_ylim(y_grid[0], y_grid[-1])

# Grid
ax.yaxis.grid(True, color=INK, alpha=0.12, linewidth=0.6, linestyle="--")

# Style
ax.set_title("contour-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14)
ax.set_xlabel(WIND, fontsize=10, color=INK, labelpad=10)
ax.set_ylabel(PRESSURE, fontsize=10, color=INK, labelpad=10)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
sns.despine(ax=ax)

# Colorbar chrome (theme-adaptive)
cbar_ax = cbar.ax
cbar_ax.tick_params(labelsize=8, colors=INK_SOFT, length=0)
cbar_ax.yaxis.label.set_color(INK)
cbar_ax.yaxis.label.set_fontsize(9)
cbar_ax.set_facecolor(ELEVATED_BG)
for spine in cbar_ax.spines.values():
    spine.set_color(INK_SOFT)
    spine.set_linewidth(0.8)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
