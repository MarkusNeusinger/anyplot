"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint diverging ramp for fields: blue = cold, red = warm, page color at zero
DIV_FIELDS = [(0.0, "#4467A3"), (0.5, PAGE_BG), (1.0, "#AE3030")]
imprint_div = LinearSegmentedColormap.from_list("imprint_div", DIV_FIELDS)

# Constants
YEAR = "year"  # role: year
ANOMALY = "anomaly"  # role: anomaly

# Data
np.random.seed(42)
years = np.arange(1850, 2025)
baseline_trend = np.concatenate(
    [
        np.linspace(-0.3, -0.2, 60),
        np.linspace(-0.2, -0.1, 40),
        np.linspace(-0.1, 0.1, 30),
        np.linspace(0.1, 0.5, 25),
        np.linspace(0.5, 1.3, 20),
    ]
)
noise = np.random.normal(0, 0.12, len(years))
df = pd.DataFrame({YEAR: years, ANOMALY: baseline_trend + noise})

# Plot — landscape 3200×1800 px (stripes need a wide format per spec)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

df = df.sort_values(YEAR)
vmax = df[ANOMALY].abs().max()

sns.heatmap(
    df[ANOMALY].to_numpy().reshape(1, -1),
    ax=ax,
    cmap=imprint_div,
    center=0,
    vmin=-vmax,
    vmax=vmax,
    cbar=False,
    xticklabels=False,
    yticklabels=False,
    square=False,
    linewidths=0,
    linecolor="none",
)

# Pure stripes: no axes, labels or gridlines per spec
ax.set_axis_off()
# Band about 2.9:1: 0.98 × 3200 = 3136 px wide, 0.60 × 1800 = 1080 px tall
ax.set_position([0.01, 0.20, 0.98, 0.60])

# Title
title = "heatmap-stripes-climate · python · seaborn · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(round(12 * ratio), 8)
fig.text(0.5, 0.90, title, ha="center", va="center", fontsize=title_fontsize, fontweight="medium", color=INK)

# Save — no bbox_inches='tight' to preserve the exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
