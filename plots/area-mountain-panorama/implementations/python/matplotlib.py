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
from scipy.ndimage import gaussian_filter1d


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
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak

# Constants
ANCHOR = "Matterhorn"  # the summit the panorama is built around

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
walk = gaussian_filter1d(np.cumsum(np.random.randn(n_pts) * 1.5), sigma=22, mode="nearest")
walk = (walk - walk.min()) / (walk.max() - walk.min())
ridge = 3000 + walk * 700

# Asymmetric triangular tent functions — steep linear flanks, sharp pointed apexes.
# Each flank keeps falling past the base ridge, so np.maximum meets it without a step.
for _, pos, elev in peaks:
    col_base = max(elev - np.random.uniform(900, 1300), 2900)
    left_w = np.random.uniform(5.0, 8.5)  # half-widths (degrees) down to col_base
    right_w = np.random.uniform(7.0, 11.5)
    half_width = np.where(angle < pos, left_w, right_w)
    tent = elev - (elev - col_base) * np.abs(angle - pos) / half_width
    ridge = np.maximum(ridge, tent)

# Rocky jaggedness: lightly smoothed high-frequency noise for rugged alpine texture
ridge = ridge + gaussian_filter1d(np.random.randn(n_pts) * 22, sigma=1.5)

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
y_max = top_peak * 1.58  # headroom for five label tiers
y_floor = y_min - 100  # fill baseline, just below the visible axis

# Top 3 summits by elevation get extra emphasis; the anchor is the Matterhorn
top_elevations = set(summits[ELEVATION].nlargest(3))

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

# Axes
ax.set_ylim(y_min, y_max)
ax.set_xlim(x_min, x_max)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)

title = "Wallis Alps · area-mountain-panorama · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)

# Compass bearings on x-axis: the sweep starts at due west and turns 45° per tick
compass_labels = ["W", "SW", "S", "SE", "E", "NE"]
ax.set_xticks(x_min + 45 * np.arange(len(compass_labels)))
ax.set_xticklabels(compass_labels, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)

plt.tight_layout(pad=0.8)

# Peak labels: tiered labels, none overlapping another and no leader crossing one
renderer = fig.canvas.get_renderer()
px_per_deg = ax.get_window_extent().width / (x_max - x_min)
px_per_m = ax.get_window_extent().height / (y_max - y_min)
tier_base = top_peak * 1.04
labels = []
for _, row in summits.iterrows():
    name, pos, elev = row[PEAK], row[ANGLE], row[ELEVATION]
    if name == ANCHOR:
        text_color, text_weight, line_color = INK, "bold", INK
        line_alpha, line_width, fsize = 0.85, 1.2, 10
    elif elev in top_elevations:
        text_color, text_weight, line_color = INK_SOFT, "semibold", INK_SOFT
        line_alpha, line_width, fsize = 0.65, 0.9, 9
    else:
        text_color, text_weight, line_color = INK_SOFT, "regular", INK_SOFT
        line_alpha, line_width, fsize = 0.45, 0.7, 8
    text = ax.text(
        pos,
        tier_base,
        f"{name}\n{elev:,.0f} m",
        ha="center",
        va="bottom",
        fontsize=fsize,
        fontweight=text_weight,
        color=text_color,
        linespacing=1.3,
        zorder=5,
    )
    box = text.get_window_extent(renderer)
    labels.append((text, pos, elev, box.width / px_per_deg / 2 + 0.5, line_color, line_alpha, line_width))

n_tiers = 5
tier_pitch = max(label[0].get_window_extent(renderer).height for label in labels) * 1.1 / px_per_m
# Each label is a (tier, alignment) slot: the anchor sits first, centred on the top tier; the others take the
# lowest tier, then the alignment, where no label overlaps another and no leader runs through a lower label.
spans = {"center": (-1.0, 1.0), "left": (-0.04, 2.0), "right": (-2.0, 0.04)}
placed = {}
order = sorted(range(len(labels)), key=lambda k: labels[k][0].get_text().split("\n")[0] != ANCHOR)


def clear(a, b):
    (ta, ha_a), (tb, ha_b) = placed[a], placed[b]
    span_a = [labels[a][1] + f * labels[a][3] for f in spans[ha_a]]
    span_b = [labels[b][1] + f * labels[b][3] for f in spans[ha_b]]
    if ta == tb:
        return span_a[1] < span_b[0] or span_b[1] < span_a[0]
    low, high = (b, a) if ta > tb else (a, b)
    low_span = span_b if low == b else span_a
    return not low_span[0] < labels[high][1] < low_span[1]


slots = {}
for i in order:
    is_anchor = labels[i][0].get_text().startswith(ANCHOR)
    slots[i] = [
        (t, h)
        for t in range(n_tiers)
        for h in spans
        if (not is_anchor or (t, h) == (n_tiers - 1, "center"))
        and labels[i][1] + spans[h][0] * labels[i][3] >= x_min
        and labels[i][1] + spans[h][1] * labels[i][3] <= x_max
    ]
# Backtracking over the slots, so an early label never boxes in a later one
tried = [0] * len(order)
k = 0
steps = 0
while 0 <= k < len(order) and steps < 20000:
    i = order[k]
    while tried[k] < len(slots[i]):
        placed[i] = slots[i][tried[k]]
        tried[k] += 1
        steps += 1
        if all(clear(i, j) for j in placed if j != i):
            k += 1
            break
        del placed[i]
    else:
        tried[k] = 0
        k -= 1
        placed.pop(order[k], None)
# Data that leaves no collision-free layout: spread the unplaced labels over the tiers
for i in order:
    placed.setdefault(i, (i % n_tiers, "center"))

for i, (text, pos, elev, _half, line_color, line_alpha, line_width) in enumerate(labels):
    tier, align = placed[i]
    level = tier_base + tier * tier_pitch
    text.set_y(level)
    text.set_ha(align)
    ax.plot([pos, pos], [elev + 20, level - 30], color=line_color, linewidth=line_width, alpha=line_alpha, zorder=4)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
