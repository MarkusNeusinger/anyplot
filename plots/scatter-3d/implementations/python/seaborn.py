"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Imprint palette, position 1
BRAND = "#009E73"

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
    },
)

# Constants
N_SAMPLES = 150
SEED = 42
SOIL_PH = "Soil pH"  # role: x
ORGANIC_MATTER = "Organic matter (%)"  # role: y
MOISTURE = "Moisture content (%)"  # role: z

# Data
np.random.seed(SEED)
n_per_site = [N_SAMPLES // 3, N_SAMPLES // 3, N_SAMPLES - 2 * (N_SAMPLES // 3)]
site_means = [(5.4, 6.0, 24.0), (6.8, 3.0, 36.0), (7.4, 5.0, 12.0)]
blocks = [
    np.column_stack([np.random.normal(mean[i], spread, n) for i, spread in enumerate((0.3, 0.8, 4.0))])
    for mean, n in zip(site_means, n_per_site, strict=True)
]
df = pd.DataFrame(np.vstack(blocks), columns=[SOIL_PH, ORGANIC_MATTER, MOISTURE])

# Plot
fig = plt.figure(figsize=(8, 4.5), dpi=400)
ax = fig.add_subplot(111, projection="3d")

ax.scatter(df[SOIL_PH], df[ORGANIC_MATTER], df[MOISTURE], c=BRAND, s=60, alpha=0.7, edgecolors=PAGE_BG, linewidth=0.4)

ax.set_xlabel(SOIL_PH, fontsize=10, labelpad=6)
ax.set_ylabel(ORGANIC_MATTER, fontsize=10, labelpad=6)
ax.set_zlabel(MOISTURE, fontsize=10, labelpad=6)
ax.set_title("Soil sample properties · scatter-3d · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium")
ax.tick_params(axis="both", labelsize=8)

for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
    axis.pane.set_facecolor(PAGE_BG)
    axis.pane.set_edgecolor(INK_SOFT)
    axis._axinfo["grid"].update(color=INK_SOFT, linewidth=0.5, alpha=0.5)

ax.view_init(elev=20, azim=45)
ax.set_box_aspect((1.7, 1.1, 0.9), zoom=1.08)

# Save
fig.subplots_adjust(left=0.0, right=1.0, bottom=0.08, top=0.92)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
