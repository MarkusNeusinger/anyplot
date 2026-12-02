""" anyplot.ai
stem-basic: Basic Stem Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

BRAND = "#009E73"  # Imprint palette position 1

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

# Columns: set these to your table's column names
SAMPLE = "Sample Index (n)"  # role: x
AMPLITUDE = "Amplitude"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# Discrete signal samples (damped sinusoidal impulse response)
n_samples = 30
index = np.arange(n_samples)
df = pd.DataFrame({SAMPLE: index, AMPLITUDE: np.exp(-0.1 * index) * np.sin(0.5 * index) * 2.5})

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Stems: thin vertical lines from the zero baseline to each data value
ax.vlines(x=df[SAMPLE], ymin=0, ymax=df[AMPLITUDE], color=BRAND, linewidth=1.5, alpha=0.8, zorder=2)

# Markers: one uniform size per the spec's "consistent marker size" requirement
sns.scatterplot(data=df, x=SAMPLE, y=AMPLITUDE, s=200, color=BRAND, edgecolor="none", legend=False, ax=ax, zorder=3)

# Baseline at y=0
ax.axhline(y=0, color=INK_SOFT, linewidth=0.75, alpha=0.5, zorder=1)

ax.set_xlabel(SAMPLE, fontsize=10)
ax.set_ylabel(AMPLITUDE, fontsize=10)
ax.set_title("stem-basic · python · seaborn · anyplot.ai", fontsize=12)
ax.tick_params(axis="both", labelsize=8)

ax.yaxis.grid(True, linestyle="-", linewidth=0.4, alpha=0.15)
ax.set_axisbelow(True)

sns.despine(ax=ax)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
