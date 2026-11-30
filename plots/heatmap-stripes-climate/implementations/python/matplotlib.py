"""anyplot.ai
heatmap-stripes-climate: Climate Warming Stripes
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order (this plot colors by a ramp, not by group)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging ramp for fields: red (low) -> page color at the midpoint -> blue (high)
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]

# Columns: set these to your table's column names
YEAR = "Year"  # role: year
ANOMALY = "Temperature anomaly (°C)"  # role: anomaly

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Synthetic global temperature anomalies (1850-2024) relative to a 1961-1990 baseline
np.random.seed(42)
years = np.arange(1850, 2025)
base_trend = np.piecewise(
    years.astype(float),
    [years < 1910, (years >= 1910) & (years < 1945), (years >= 1945) & (years < 1975), years >= 1975],
    [
        lambda y: -0.3 + (y - 1850) * 0.002,
        lambda y: -0.2 + (y - 1910) * 0.008,
        lambda y: 0.0 + (y - 1945) * 0.001,
        lambda y: 0.03 + (y - 1975) * 0.02,
    ],
)
df = pd.DataFrame({YEAR: years, ANOMALY: base_trend + np.random.normal(0, 0.08, len(years))})

# Plot: reads only df and the constants above
# Warm = red, cold = blue: the ramp runs red -> blue, so the stripes use its reverse
imprint_div_r = LinearSegmentedColormap.from_list("imprint_div_r", [(1 - p, c) for p, c in DIV_FIELDS[::-1]])
vmax = df[ANOMALY].abs().max()
norm = TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)

# Landscape 3200x1800 canvas (figsize=(8, 4.5) at dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Stripes panel: ~3:1 aspect ratio, raised to leave room below for the colorbar scale
ax.set_position([0.02, 0.22, 0.96, 0.57])

img = ax.imshow(
    df[ANOMALY].to_numpy().reshape(1, -1),
    aspect="auto",
    cmap=imprint_div_r,
    norm=norm,
    extent=[df[YEAR].min() - 0.5, df[YEAR].max() + 0.5, 0, 1],
    interpolation="nearest",
)

# Minimal style: no axes, labels, ticks, or gridlines per spec
ax.axis("off")

# Title sits just above the stripe panel
title_str = "heatmap-stripes-climate · python · matplotlib · anyplot.ai"
title_obj = ax.set_title(title_str, fontsize=12, fontweight="medium", color=INK, pad=10)
title_obj.set_path_effects([pe.withStroke(linewidth=3, foreground=PAGE_BG)])

# Temperature anomaly scale: thin horizontal colorbar beneath the stripes
cax = fig.add_axes([0.10, 0.10, 0.80, 0.045])
cbar = fig.colorbar(img, cax=cax, orientation="horizontal")
cbar.set_ticks([-vmax, 0.0, vmax])
cbar.set_ticklabels([f"−{vmax:.1f}°C", "0", f"+{vmax:.1f}°C"])
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=2, width=0.5)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.5)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
