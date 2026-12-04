"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first categorical series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramps (style guide, "Continuous Data"): fields for the terrain fill, marks for the markers
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
imprint_seq_marks = LinearSegmentedColormap.from_list("imprint_seq_marks", SEQ_MARKS)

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
        "grid.linestyle": "-",
        "grid.linewidth": 0.5,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
np.random.seed(42)

total_distance = 120
n_points = 480
distance = np.linspace(0, total_distance, n_points)

base_profile = (
    800
    + 600 * np.sin(distance / total_distance * np.pi * 0.8)
    + 400 * np.sin(distance / total_distance * np.pi * 2.5 + 0.5)
    + 200 * np.sin(distance / total_distance * np.pi * 5 + 1.2)
    + 150 * np.cos(distance / total_distance * np.pi * 3.8)
)
noise = np.cumsum(np.random.normal(0, 2, n_points))
noise -= np.linspace(noise[0], noise[-1], n_points)
elevation = np.clip(base_profile + noise, 400, None)

# Landmarks sit on the nearest sample; every other row has no landmark name
landmark_names = pd.Series([None] * n_points, dtype="object")
for name, km in [
    ("North Peak", 8.0),
    ("Lake Valley", 28.0),
    ("Ridge Pass", 52.0),
    ("River Crossing", 75.0),
    ("Summit", 105.0),
]:
    landmark_names[np.argmin(np.abs(distance - km))] = name

df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        START_NAME: "Trailhead",
        END_NAME: "End Station",
        LANDMARK: landmark_names,
    }
)

# Plot: reads only df and the constants above
distance = df[DISTANCE].to_numpy()
elevation = df[ELEVATION].to_numpy()
total_distance = np.nanmax(distance)

# Landmarks: start and end labels from the name columns, interior ones from the landmark column
landmarks = df.loc[df[LANDMARK].notna(), [DISTANCE, ELEVATION, LANDMARK]].rename(columns={LANDMARK: "name"})
ends = pd.DataFrame(
    {
        "name": [df[START_NAME].iloc[0], df[END_NAME].iloc[-1]],
        DISTANCE: [distance[0], distance[-1]],
        ELEVATION: [elevation[0], elevation[-1]],
    }
)
landmarks = pd.concat([ends.iloc[:1], landmarks, ends.iloc[1:]], ignore_index=True)

slopes = np.abs(np.gradient(elevation, distance))
landmarks["slope"] = [slopes[np.argmin(np.abs(distance - d))] for d in landmarks[DISTANCE]]
slope_max = landmarks["slope"].max()

# Figure layout: main profile + marginal elevation KDE strip
fig = plt.figure(figsize=(8, 4.5), dpi=400)
gs = gridspec.GridSpec(1, 2, width_ratios=[20, 1], wspace=0.02)
ax = fig.add_subplot(gs[0])
ax_kde = fig.add_subplot(gs[1], sharey=ax)

# Gradient terrain fill — Imprint sequential cmap (green→blue, low→high elevation)
elev_min_val, elev_max_val = np.nanmin(elevation), np.nanmax(elevation)
elev_range = elev_max_val - elev_min_val
y_min = elev_min_val - 0.05 * elev_range
n_bands = 40
for i in range(n_bands):
    band_low = elev_min_val + i / n_bands * elev_range
    band_high = elev_min_val + (i + 1) / n_bands * elev_range
    clipped = np.clip(elevation, band_low, band_high)
    ax.fill_between(
        distance, np.full_like(distance, band_low), clipped, color=imprint_seq(i / n_bands), alpha=1.0, linewidth=0
    )
ax.fill_between(distance, y_min, np.full_like(distance, elev_min_val), color=imprint_seq(0.0), alpha=1.0, linewidth=0)

# Profile line via seaborn lineplot
sns.lineplot(data=df, x=DISTANCE, y=ELEVATION, ax=ax, color=IMPRINT_PALETTE[2], linewidth=2.0, legend=False)

# Landmark markers — slope intensity encoded via Imprint sequential cmap
for _, lm in landmarks.iterrows():
    ax.scatter(
        lm[DISTANCE],
        lm[ELEVATION],
        color=imprint_seq_marks(lm["slope"] / slope_max),
        s=90,
        edgecolor=PAGE_BG,
        linewidth=1.0,
        zorder=5,
    )

# Landmark annotations with smart positioning
for _, lm in landmarks.iterrows():
    ax.vlines(lm[DISTANCE], y_min, lm[ELEVATION], color=INK_SOFT, linewidth=0.5, linestyle=":", alpha=0.5)
    label_text = f"{lm['name']}\n{int(lm[ELEVATION])} m"
    at_end = lm[DISTANCE] <= distance[0] + 1 or lm[DISTANCE] >= total_distance - 1
    y_offset = 35 if lm[ELEVATION] < (elev_max_val - 200) and not at_end else -50
    x_offset = -28 if lm[DISTANCE] >= total_distance - 1 else (28 if lm[DISTANCE] <= 1 else 0)
    ha = "right" if lm[DISTANCE] >= total_distance - 1 else ("left" if lm[DISTANCE] <= 1 else "center")
    ax.annotate(
        label_text,
        xy=(lm[DISTANCE], lm[ELEVATION]),
        xytext=(x_offset, y_offset),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        ha=ha,
        va="bottom" if y_offset > 0 else "top",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
        zorder=6,
    )

# Marginal KDE strip — distinctive seaborn feature showing elevation distribution
sns.kdeplot(y=df[ELEVATION], ax=ax_kde, fill=True, color=IMPRINT_PALETTE[2], alpha=0.3, linewidth=1.2)
sns.rugplot(data=landmarks, y=ELEVATION, ax=ax_kde, color=IMPRINT_PALETTE[2], height=0.3, linewidth=1.5, alpha=0.7)
ax_kde.set_xlabel("")
ax_kde.set_ylabel("")
ax_kde.tick_params(left=False, labelleft=False, bottom=False, labelbottom=False)
ax_kde.set_facecolor(PAGE_BG)
sns.despine(ax=ax_kde, left=True, bottom=True)

# Style main axes
title = "area-elevation-profile · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=8)
ax.set_xlabel(DISTANCE, fontsize=10, color=INK)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.yaxis.set_major_locator(plt.MultipleLocator(200))
ax.xaxis.set_major_locator(plt.MultipleLocator(20))
sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.5)
ax.set_xlim(np.nanmin(distance), total_distance)
ax.set_ylim(bottom=y_min)

ax.text(
    0.98,
    0.02,
    "Vertical exaggeration ~10×",
    transform=ax.transAxes,
    fontsize=7,
    color=INK_MUTED,
    ha="right",
    va="bottom",
    style="italic",
)

fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.10)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
