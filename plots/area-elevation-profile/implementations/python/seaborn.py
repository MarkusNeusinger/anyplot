"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Imprint sequential ramp (style guide, "Continuous Data"): fields stops for the terrain fill
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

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
    ("Falkenhorn", 8.0),
    ("Seebach", 28.0),
    ("Wolfsjoch", 52.0),
    ("Ahrbrücke", 75.0),
    ("Hochkogel", 105.0),
]:
    landmark_names[np.argmin(np.abs(distance - km))] = name

df = pd.DataFrame(
    {DISTANCE: distance, ELEVATION: elevation, START_NAME: "Brennerau", END_NAME: "Mühlau", LANDMARK: landmark_names}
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

# Figure layout: main profile + marginal elevation KDE strip
fig = plt.figure(figsize=(8, 4.5), dpi=400)
gs = gridspec.GridSpec(1, 2, width_ratios=[20, 1], wspace=0.02)
ax = fig.add_subplot(gs[0])
ax_kde = fig.add_subplot(gs[1], sharey=ax)

# Gradient terrain fill — Imprint sequential cmap (green→blue, low→high elevation)
elev_min_val, elev_max_val = np.nanmin(elevation), np.nanmax(elevation)
elev_range = elev_max_val - elev_min_val
y_min = elev_min_val - 0.22 * elev_range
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
sns.lineplot(data=df, x=DISTANCE, y=ELEVATION, ax=ax, color=IMPRINT_PALETTE[0], linewidth=2.0, legend=False)

# Landmark markers — all alike, filled with the elevated surface and outlined in ink
ax.scatter(
    landmarks[DISTANCE],
    landmarks[ELEVATION],
    color=ELEVATED_BG,
    s=90,
    edgecolor=INK,
    linewidth=1.5,
    zorder=5,
    clip_on=False,
)

# Landmark annotations: above the point on a peak or slope, below it (inside the fill) in a valley,
# end labels beside their own end point
window = 8.0
for _, lm in landmarks.iterrows():
    ax.vlines(lm[DISTANCE], y_min, lm[ELEVATION], color=INK_SOFT, linewidth=1.0, linestyle=":", alpha=0.8)
    label_text = f"{lm['name']}\n{int(lm[ELEVATION])} m"
    at_start = lm[DISTANCE] <= distance[0] + 1
    at_end = lm[DISTANCE] >= total_distance - 1
    near = np.abs(distance - lm[DISTANCE]) <= window
    in_valley = np.nanmax(elevation[near]) - lm[ELEVATION] > 100
    below = at_start or at_end or in_valley
    ax.annotate(
        label_text,
        xy=(lm[DISTANCE], lm[ELEVATION]),
        xytext=(6 if at_start else (-6 if at_end else 0), -10 if below else 14),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=INK,
        ha="left" if at_start else ("right" if at_end else "center"),
        va="top" if below else "bottom",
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

fig.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.10)

# Exaggeration: metres per inch along x over metres per inch along y, from the drawn axes
ax_pos = ax.get_position()
x_m_per_in = (np.nanmax(distance) - np.nanmin(distance)) * 1000 / (ax_pos.width * fig.get_figwidth())
y_m_per_in = (ax.get_ylim()[1] - ax.get_ylim()[0]) / (ax_pos.height * fig.get_figheight())
exaggeration = round(x_m_per_in / y_m_per_in, -1)

ax.text(
    0.98,
    0.02,
    f"Vertical exaggeration ~{exaggeration:.0f}×",
    transform=ax.transAxes,
    fontsize=7,
    color=INK_MUTED,
    ha="right",
    va="bottom",
    style="italic",
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
