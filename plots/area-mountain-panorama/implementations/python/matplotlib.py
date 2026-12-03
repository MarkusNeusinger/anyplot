"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1
SKY_TOP = "#E8C8A0" if THEME == "light" else "#252D40"
# Dark silhouette fill: very dark near-black for photo-like alpine silhouette
MOUNTAIN_FILL = "#23231F" if THEME == "light" else "#0D0D0B"

# Columns: set these to your table's column names
ANGLE = "Viewing angle (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peaks

# Data: replace this block with your own skyline table, for example df = pd.read_csv("skyline.csv")
# One row per skyline sample; PEAK names the summit at that sample and is empty elsewhere.
# Wallis (Valais) summit panorama, ordered W → E
peaks = [
    ("Weisshorn", 12, 4506),
    ("Zinalrothorn", 30, 4221),
    ("Ober Gabelhorn", 45, 4063),
    ("Dent Blanche", 58, 4358),
    ("Dent d'Hérens", 76, 4171),
    ("Matterhorn", 92, 4478),
    ("Breithorn", 120, 4164),
    ("Pollux", 132, 4092),
    ("Castor", 139, 4223),
    ("Liskamm", 152, 4527),
    ("Monte Rosa", 170, 4634),
    ("Strahlhorn", 192, 4190),
    ("Rimpfischhorn", 204, 4199),
    ("Allalinhorn", 215, 4027),
    ("Alphubel", 225, 4206),
    ("Täschhorn", 236, 4491),
    ("Dom", 250, 4545),
]

# Skyline construction — piecewise-linear triangular tent peaks (NOT Gaussian)
np.random.seed(42)
n_pts = 2000
angle = np.linspace(0, 262, n_pts)

# Base ridge: smoothed random walk in the 3000–3700 m belt (foothills + minor cols)
walk = np.cumsum(np.random.randn(n_pts) * 1.5)
sigma_walk = 22
g = np.arange(-3 * sigma_walk, 3 * sigma_walk + 1)
kernel_walk = np.exp(-(g**2) / (2 * sigma_walk**2))
walk = np.convolve(walk, kernel_walk / kernel_walk.sum(), mode="same")
walk = (walk - walk.min()) / (walk.max() - walk.min())
ridge = 3000 + walk * 700

# Asymmetric triangular tent functions: linear flanks fall from the apex with their own slope
# per side and run down into the base ridge, so the skyline stays continuous
for _, pos, elev in peaks:
    slope_left = np.random.uniform(110, 200)  # metres lost per degree, steeper on one side
    slope_right = np.random.uniform(90, 170)
    dx = angle - pos
    tent = elev - np.where(dx < 0, -dx * slope_left, dx * slope_right)
    ridge = np.maximum(ridge, tent)

# Rocky jaggedness: lightly smoothed high-frequency noise for rugged alpine texture
rock_noise = np.random.randn(n_pts) * 22
sigma_r = 1.5
g2 = np.arange(-5, 6)
k2 = np.exp(-(g2**2) / (2 * sigma_r**2))
rock_noise = np.convolve(rock_noise, k2 / k2.sum(), mode="same")
ridge = ridge + rock_noise

# Pin the apex of every labeled summit to its true height after the noise
peak_names = np.full(n_pts, None, dtype=object)
for name, pos, elev in peaks:
    apex_idx = int(np.argmin(np.abs(angle - pos)))
    ridge[apex_idx] = elev
    peak_names[apex_idx] = name

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, PEAK: peak_names})

# Plot: reads only df and the constants above
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
summits = df.dropna(subset=[PEAK]).sort_values(ANGLE)
top_peak = summits[ELEVATION].max()
y_min = np.floor(df[ELEVATION].min() / 100) * 100 - 500  # lower bound: ridgeline in the upper portion
N_TIERS, TIER_STEP = 5, 300  # label tiers and their spacing in metres
y_max = top_peak + 200 + TIER_STEP * (N_TIERS - 1) + 420  # headroom for the label tiers
y_floor = y_min - 100  # fill baseline, just below the visible axis

# Top 3 summits by elevation get extra emphasis; the anchor is the Matterhorn
top_elevations = set(summits[ELEVATION].nlargest(3))
ANCHOR = "Matterhorn"

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Sky gradient above ridgeline (dusk mood: warm peach for light, deep navy for dark)
sky_cmap = LinearSegmentedColormap.from_list("sky", [PAGE_BG, SKY_TOP])
sky_gradient = np.linspace(0, 1, 256).reshape(-1, 1)
ax.imshow(
    sky_gradient,
    extent=(x_min, x_max, y_floor, y_max),
    aspect="auto",
    cmap=sky_cmap,
    origin="lower",
    zorder=1,
    interpolation="bilinear",
)

# Mountain silhouette — dark solid fill (photo-like silhouette, evening/dusk feel)
ax.fill_between(df[ANGLE], y_floor, df[ELEVATION], color=MOUNTAIN_FILL, linewidth=0, zorder=2)
# Brand-green ridge highlight line for identity against the dark mountain body
ax.plot(df[ANGLE], df[ELEVATION], color=BRAND, linewidth=1.0, alpha=0.7, zorder=3)

# Peak labels on vertical tiers with thin leader lines. Each label takes the first tier and
# where it overlaps no other label and
# no leader line crosses a label; label width is estimated from its text.
label_levels = top_peak + 200 + TIER_STEP * np.arange(N_TIERS)
deg_per_pt = (x_max - x_min) / (fig.get_figwidth() * 72 * 0.85)
placed = []  # (position, span lo, span hi, tier)
slots = []  # (tier, shift) per summit
for _, row in summits.iterrows():
    pos = row[ANGLE]
    fsize_est = 10 if row[PEAK] == ANCHOR else 9 if row[ELEVATION] in top_elevations else 8
    width = max(len(row[PEAK]), 7) * 0.75 * fsize_est * deg_per_pt + 6.0
    spans = {d: (pos + d - width / 2, pos + d + width / 2) for d in (0,)}
    # clashes: labels overlapping in one tier, or a leader line running through a neighbouring label
    clashes = {
        (t, d): 0.01 * t
        + 0.001 * abs(d)
        + 10 * (spans[d][0] < x_min or spans[d][1] > x_max)
        + sum(
            10 * (spans[d][0] < hi and spans[d][1] > lo)
            if pt == t
            else 3 * (lo <= pos <= hi if pt < t else spans[d][0] <= p <= spans[d][1])
            for p, lo, hi, pt in placed
        )
        for d in spans
        for t in range(N_TIERS)
    }
    best = min(clashes, key=clashes.get)
    placed.append((pos, *spans[best[1]], best[0]))
    slots.append(best)

for (_, row), (tier, shift) in zip(summits.iterrows(), slots, strict=True):
    name, pos, elev = row[PEAK], row[ANGLE], row[ELEVATION]
    level = label_levels[tier]

    if name == ANCHOR:
        text_color, text_weight, line_color = INK, "bold", INK
        line_alpha, line_width, fsize = 0.85, 1.2, 10
    elif elev in top_elevations:
        text_color, text_weight, line_color = INK_SOFT, "semibold", INK_SOFT
        line_alpha, line_width, fsize = 0.65, 0.9, 9
    else:
        text_color, text_weight, line_color = INK_SOFT, "regular", INK_SOFT
        line_alpha, line_width, fsize = 0.45, 0.7, 8

    ax.plot([pos, pos], [elev + 20, level - 50], color=line_color, linewidth=line_width, alpha=line_alpha, zorder=4)
    ax.text(
        pos + shift,
        level,
        f"{name}\n{elev:,.0f} m",
        ha="center",
        va="bottom",
        fontsize=fsize,
        fontweight=text_weight,
        color=text_color,
        linespacing=1.3,
        zorder=5,
    )

# Axes
ax.set_ylim(y_min, y_max)
ax.set_xlim(x_min, x_max)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)

title = "Wallis Alps · area-mountain-panorama · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)

# Compass directions on x-axis: one tick per 45 degrees of the viewing angle
compass_labels = ["W", "SW", "S", "SE", "E", "NE"]
ax.set_xticks(x_min + 45 * np.arange(len(compass_labels)))
ax.set_xticklabels(compass_labels, fontsize=8, color=INK_SOFT)
ax.set_xlabel("Viewing direction (45° per tick)", fontsize=10, color=INK)
ax.tick_params(axis="x", colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)

plt.tight_layout(pad=0.8)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
