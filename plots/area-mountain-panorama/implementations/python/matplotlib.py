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

# Constants
COMPASS = ["W", "NW", "N", "NE", "E", "SE", "S", "SW"]  # compass points, 45° apart, looking north

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: name
IS_PEAK = "Labeled summit"  # role: peaks
ANCHOR = "Anchor summit"  # role: extra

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

# Asymmetric triangular tent functions — steep linear flanks, sharp pointed apexes
for _, pos, elev in peaks:
    np.random.uniform(900, 1300)  # keep the random stream of the earlier skyline
    col_base = 2900  # below the base ridge, so every flank runs down into the cols
    left_w = np.random.uniform(5.0, 8.5)  # asymmetric half-widths in degrees
    right_w = np.random.uniform(7.0, 11.5)

    tent = np.zeros(n_pts)
    mask_l = (angle >= pos - left_w) & (angle < pos)
    if mask_l.any():
        t_l = (angle[mask_l] - (pos - left_w)) / left_w
        tent[mask_l] = col_base + t_l * (elev - col_base)
    mask_r = (angle > pos) & (angle <= pos + right_w)
    if mask_r.any():
        t_r = 1.0 - (angle[mask_r] - pos) / right_w
        tent[mask_r] = col_base + t_r * (elev - col_base)
    apex_idx = int(np.argmin(np.abs(angle - pos)))
    tent[apex_idx] = elev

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
is_anchor = np.zeros(n_pts, dtype=bool)
is_peak = np.zeros(n_pts, dtype=bool)
for name, pos, elev in peaks:
    apex_idx = int(np.argmin(np.abs(angle - pos)))
    ridge[apex_idx] = elev
    peak_names[apex_idx] = name
    is_peak[apex_idx] = True
    is_anchor[apex_idx] = name == "Matterhorn"  # the summit the panorama is anchored on

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, PEAK: peak_names, IS_PEAK: is_peak, ANCHOR: is_anchor})

# Plot: reads only df and the constants above
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
summits = df[df[IS_PEAK].eq(True) & df[PEAK].notna()].sort_values(ANGLE)
top_peak = summits[ELEVATION].max()
y_min = np.floor(df[ELEVATION].min() / 100) * 100 - 500  # lower bound: ridgeline in the upper portion
y_max = top_peak * 1.4350  # headroom for six label tiers
y_floor = y_min - 100  # fill baseline, just below the visible axis

# Top 3 summits by elevation get extra emphasis; the anchor is the Matterhorn
top_elevations = set(summits[ELEVATION].nlargest(3))

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Sky gradient above ridgeline (dusk mood: warm peach for light, deep navy for dark)
sky_cmap = LinearSegmentedColormap.from_list("sky", [PAGE_BG, SKY_TOP])
sky_gradient = np.linspace(0, 1, 256).reshape(-1, 1)
sky = ax.imshow(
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

# Axes
ax.set_ylim(y_min, y_max)
ax.set_xlim(x_min, x_max)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)

title = "Wallis Alps · area-mountain-panorama · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)

# Compass points every 45 degrees of bearing, starting at the western edge of the view
compass_ticks = np.arange(x_min, x_max + 1e-9, 45)
ax.set_xticks(compass_ticks)
ax.set_xticklabels([COMPASS[i % len(COMPASS)] for i in range(len(compass_ticks))], fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)

plt.tight_layout(pad=0.8)

# Peak labels: staggered tiers, chosen so no leader line crosses a neighbouring label
N_TIERS = 4
renderer = fig.canvas.get_renderer()
to_data = ax.transData.inverted()
label_artists = []
label_share = 0.0
for _, row in summits.iterrows():
    name, pos, elev = row[PEAK], row[ANGLE], row[ELEVATION]
    anchor = row[ANCHOR] is True or row[ANCHOR] == 1

    if anchor:
        text_color, text_weight, line_color = INK, "bold", INK
        line_alpha, line_width, fsize = 0.85, 1.2, 10
    elif elev in top_elevations:
        text_color, text_weight, line_color = INK_SOFT, "semibold", INK_SOFT
        line_alpha, line_width, fsize = 0.65, 0.9, 9
    else:
        text_color, text_weight, line_color = INK_SOFT, "regular", INK_SOFT
        line_alpha, line_width, fsize = 0.45, 0.7, 8

    label = ax.text(
        pos,
        y_min,
        f"{name}\n{elev:,.0f} m",
        ha="center",
        va="bottom",
        fontsize=fsize,
        fontweight=text_weight,
        color=text_color,
        linespacing=1.3,
        zorder=5,
    )
    box = label.get_window_extent(renderer)
    width = np.ptp(to_data.transform([(box.x0, 0), (box.x1, 0)])[:, 0])
    label_artists.append((label, pos, elev, width, line_color, line_alpha, line_width))
    label_share = max(label_share, box.height / ax.get_window_extent().height)  # tallest label, share of the axes

# Tier spacing follows the tallest label; the y range grows until the top tier fits
tier_gap = 1.12 * label_share
base_level = top_peak * 1.09
y_max = y_min + (base_level - y_min) / (1 - (N_TIERS - 1) * tier_gap - label_share - 0.02)
ax.set_ylim(y_min, y_max)
sky.set_extent((x_min, x_max, y_floor, y_max))
tier_levels = base_level + tier_gap * (y_max - y_min) * np.arange(N_TIERS)

# Backtracking search: each label takes a tier and an alignment (centered, starting or ending at its leader)
# so that no label overlaps another and no leader line passes through a label
margin = 0.01 * (x_max - x_min)
options = [
    (t, a) for t in range(len(tier_levels)) for a in (0.5, 0.0, 1.0)
]  # alignment: share of width left of the leader
n_labels = len(label_artists)
picked = [None] * n_labels
next_option = [0] * n_labels
k = 0
steps = 0
while 0 <= k < n_labels and steps < 300000:
    steps += 1
    _, pos, _, width, *_ = label_artists[k]
    while next_option[k] < len(options):
        tier, align = options[next_option[k]]
        next_option[k] += 1
        left, right = pos - align * width, pos + (1 - align) * width
        clear = True
        for j in range(k):
            _, p_pos, _, p_width, *_ = label_artists[j]
            p_tier, p_align = options[picked[j]]
            p_left, p_right = p_pos - p_align * p_width, p_pos + (1 - p_align) * p_width
            if p_tier == tier and left < p_right + margin and right > p_left - margin:
                clear = False
            elif p_tier > tier and left - margin < p_pos < right + margin:
                clear = False
            elif p_tier < tier and p_left - margin < pos < p_right + margin:
                clear = False
            if not clear:
                break
        if clear:
            picked[k] = next_option[k] - 1
            k += 1
            if k < n_labels:
                next_option[k] = 0
            break
    else:
        k -= 1
if k < n_labels:  # no clean arrangement found: stagger by index
    picked = [(i % 3) * 3 for i in range(n_labels)]

for (label, pos, elev, width, line_color, line_alpha, line_width), choice in zip(label_artists, picked, strict=True):
    tier, align = options[choice]
    level = tier_levels[tier]
    label.set_position((pos + (0.5 - align) * width, level))
    ax.plot([pos, pos], [elev + 20, level - 50], color=line_color, linewidth=line_width, alpha=line_alpha, zorder=4)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
