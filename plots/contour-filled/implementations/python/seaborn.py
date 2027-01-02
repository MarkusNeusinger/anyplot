"""anyplot.ai
contour-filled: Filled Contour Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential colormap, fields stops (colored bands fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Configure seaborn theme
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

# Constants
LEVEL_STEP = 5  # °C between contour levels, cut at round values

# Columns: set these to your table's column names
LONGITUDE = "Model longitude (°E)"  # role: x
LATITUDE = "Model latitude (°N)"  # role: y
TEMPERATURE = "Model temperature (°C)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("field.csv")
# Invented planet: about 27 °C at the equator, about -25 °C at both poles,
# warm bulge in the eastern half and a cold one in the western half
lon, lat = np.meshgrid(np.linspace(-180, 180, 300), np.linspace(-90, 90, 300))
lat_rad = np.radians(lat)
zonal_mean = -25 + 49 * np.cos(lat_rad) ** 2
hemisphere_bulge = 3 * np.sin(np.radians(lon)) * np.cos(lat_rad) ** 2
df = pd.DataFrame({LONGITUDE: lon.ravel(), LATITUDE: lat.ravel(), TEMPERATURE: (zonal_mean + hemisphere_bulge).ravel()})

# Plot: reads only df and the constants above
grid = df.pivot_table(index=LATITUDE, columns=LONGITUDE, values=TEMPERATURE)
z_min, z_max = np.nanmin(grid.to_numpy()), np.nanmax(grid.to_numpy())
levels = np.arange(
    np.floor(round(z_min / LEVEL_STEP, 6)) * LEVEL_STEP,
    (np.ceil(round(z_max / LEVEL_STEP, 6)) + 0.5) * LEVEL_STEP,
    LEVEL_STEP,
)

n_bands = len(levels) - 1
band_cmap = ListedColormap(imprint_seq((np.arange(n_bands) + 0.5) / n_bands))
band_norm = BoundaryNorm(levels, n_bands)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Fine grid of cells coloured by band: sns.heatmap draws the filled bands
z_grid = grid.iloc[::-1]
sns.heatmap(
    z_grid,
    ax=ax,
    cmap=band_cmap,
    norm=band_norm,
    xticklabels=False,
    yticklabels=False,
    cbar_kws={"ticks": levels, "shrink": 0.95, "pad": 0.02},
)
cell_x = np.arange(grid.shape[1]) + 0.5
cell_y = np.arange(grid.shape[0]) + 0.5
ax.contour(cell_x, cell_y, z_grid.to_numpy(), levels=levels, colors=INK_SOFT, linewidths=0.4, alpha=0.5)

lon_ticks = np.arange(-180, 181, 60)
lat_ticks = np.arange(-90, 91, 30)
ax.set_xticks(np.interp(lon_ticks, grid.columns, cell_x), labels=lon_ticks)
ax.set_yticks(np.interp(lat_ticks, z_grid.index[::-1], cell_y[::-1]), labels=lat_ticks)

cbar = ax.collections[0].colorbar
cbar.set_label(TEMPERATURE, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_visible(True)

# Style
ax.set_xlabel(LONGITUDE, fontsize=10, color=INK)
ax.set_ylabel(LATITUDE, fontsize=10, color=INK)
ax.set_title("contour-filled · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, rotation=0)
ax.grid(False)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
