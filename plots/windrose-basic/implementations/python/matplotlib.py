""" anyplot.ai
windrose-basic: Wind Rose Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks stops): ordered speed bins take discrete steps of it, calm to strong
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
N_SECTORS = 16  # compass sectors of the rose, 22.5 degrees each
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
SPEED_EDGES = [0, 3, 6, 9, 12, 15, np.inf]  # speed bin edges in m/s, the last bin is open-ended

# Columns: set these to your table's column names
DIRECTION = "Wind direction (deg)"  # role: direction
SPEED = "Wind speed (m/s)"  # role: speed

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
# Simulated annual wind measurements (8760 hourly readings) with prevailing westerly winds
np.random.seed(42)
n_observations = 8760
directions_main = np.random.normal(240, 30, int(n_observations * 0.5))  # SW prevailing
directions_secondary = np.random.normal(315, 25, int(n_observations * 0.3))  # NW secondary
directions_random = np.random.uniform(0, 360, int(n_observations * 0.2))  # Random
directions = np.concatenate([directions_main, directions_secondary, directions_random]) % 360

# Weibull speeds (common for wind data); scale 7.5 gives a mean near 6.6 m/s and keeps the
# 15+ m/s tail bin at about 1% of observations so it stays visible in the rose
speeds = np.clip(np.random.weibull(2.2, len(directions)) * 7.5, 0, 25)
df = pd.DataFrame({DIRECTION: directions, SPEED: speeds})

# Plot: reads only df and the constants above
df = df.dropna(subset=[DIRECTION, SPEED])
sector_width = 360 / N_SECTORS
sector = np.floor(((df[DIRECTION] + sector_width / 2) % 360) / sector_width).astype(
    int
)  # sector centered on its compass direction
speed_bin = np.digitize(df[SPEED], SPEED_EDGES[1:-1])
n_bins = len(SPEED_EDGES) - 1
counts = np.zeros((N_SECTORS, n_bins))
np.add.at(counts, (sector.to_numpy(), speed_bin), 1)
freq_matrix = counts / len(df) * 100  # percent of all observations

speed_labels = [f"{SPEED_EDGES[j]}-{SPEED_EDGES[j + 1]}" for j in range(n_bins - 1)] + [f"{SPEED_EDGES[-2]}+"]
direction_centers = np.radians(np.arange(N_SECTORS) * sector_width)

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"}, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.06, right=0.66, top=0.86, bottom=0.06)

# Bar width slightly less than the sector width for visual clarity
bar_width = np.radians(sector_width - 2.5)

# Stack the bars for each speed category
bottoms = np.zeros(N_SECTORS)
for j in range(n_bins):
    ax.bar(
        direction_centers,
        freq_matrix[:, j],
        width=bar_width,
        bottom=bottoms,
        color=imprint_seq(j / (n_bins - 1)),
        edgecolor=PAGE_BG,
        linewidth=0.4,
        label=f"{speed_labels[j]} m/s",
    )
    bottoms += freq_matrix[:, j]

# North at top, clockwise (meteorological convention)
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_xticks(direction_centers)
ax.set_xticklabels(COMPASS, fontsize=10, fontweight="bold", color=INK)

# Radial axis: frequency percentage
max_freq = np.ceil(bottoms.max() * 1.1)
ax.set_ylim(0, max_freq)
yticks = np.arange(0, max_freq + 1, 2)
ax.set_yticks(yticks)
ax.set_yticklabels([f"{int(y)}%" for y in yticks], fontsize=8, color=INK_SOFT)

# Subtle grid and polar spine
ax.grid(True, alpha=0.15, linestyle="-", color=INK_SOFT, linewidth=0.5)
ax.spines["polar"].set_color(INK_SOFT)
ax.spines["polar"].set_linewidth(0.4)

ax.set_title(
    "windrose-basic · python · matplotlib · anyplot.ai", fontsize=10, fontweight="medium", color=INK, pad=16, loc="left"
)

# Legend in the right margin reserved by subplots_adjust
leg = ax.legend(
    title="Wind Speed",
    title_fontsize=10,
    fontsize=8,
    loc="upper left",
    bbox_to_anchor=(0.68, 0.94),
    bbox_transform=fig.transFigure,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
plt.setp(leg.get_title(), color=INK)
plt.setp(leg.get_texts(), color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
