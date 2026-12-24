""" anyplot.ai
histogram-2d: 2D Histogram Heatmap
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, PowerNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
X = "Age (years)"  # role: x
Y = "Systolic blood pressure (mmHg)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("adults.csv")
rng = np.random.default_rng(42)
n_adults = 20000
age = rng.uniform(20, 80, n_adults)
pressure = rng.normal(108 + 0.6 * (age - 20), 7 + 0.22 * (age - 20))
df = pd.DataFrame({X: age, Y: pressure})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

points = df[[X, Y]].dropna()
# Square-root color scale spreads the many low-count bins over the ramp
h = ax.hist2d(points[X], points[Y], bins=40, cmap=imprint_seq, cmin=1, norm=PowerNorm(0.5))

top = h[0][~np.isnan(h[0])].max()
ticks = [t for t in (1, 5, 10, 20, 40, 60, 80, 100, 150, 200) if t <= top]
cbar = fig.colorbar(h[3], ax=ax, pad=0.02, ticks=ticks)
cbar.ax.set_yticklabels([str(t) for t in ticks])
cbar.set_label("Adults per bin (count)", fontsize=10, color=INK)
cbar.ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_xlabel(X, fontsize=10, color=INK)
ax.set_ylabel(Y, fontsize=10, color=INK)
ax.set_title("histogram-2d · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
