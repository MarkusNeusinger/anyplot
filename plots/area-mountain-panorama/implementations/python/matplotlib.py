""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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

# Constants
ANCHOR = "Matterhorn"  # the summit the panorama emphasizes
COMPASS = ["W", "SW", "S", "SE", "E"]  # one label every 45° of bearing
COMPASS_STEP = 45

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak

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
walk = gaussian_filter1d(np.cumsum(np.random.randn(n_pts) * 1.5), 22, mode="constant", truncate=3)
walk = (walk - walk.min()) / (walk.max() - walk.min())
ridge = 3000 + walk * 700

# Asymmetric triangular tent functions — steep linear flanks, sharp pointed apexes.
# Each flank starts on the ridge built so far, so it runs down into the col without a step.
for _, pos, elev in peaks:
    left_w = np.random.uniform(5.0, 8.5)  # asymmetric half-widths in degrees
    right_w = np.random.uniform(7.0, 11.5)
    i_l = int(np.searchsorted(angle, pos - left_w))
    i_r = int(np.searchsorted(angle, pos + right_w, side="right")) - 1
    i_p = int(np.argmin(np.abs(angle - pos)))
    tent = np.zeros(n_pts)
    tent[i_l : i_p + 1] = np.linspace(ridge[i_l], elev, i_p - i_l + 1)
    tent[i_p : i_r + 1] = np.linspace(elev, ridge[i_r], i_r - i_p + 1)
    ridge = np.maximum(ridge, tent)

# Rocky jaggedness: lightly smoothed high-frequency noise for rugged alpine texture
rock_noise = gaussian_filter1d(np.random.randn(n_pts) * 22, 1.5, mode="constant", truncate=3.3)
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
y_max = top_peak * 1.22  # headroom for the label ladder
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

# Axes, title and chrome (set before the labels are measured, so the layout is final)
ax.set_ylim(y_min, y_max)
ax.set_xlim(x_min, x_max)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)

title = "Wallis Alps · area-mountain-panorama · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)

# Compass bearings on x-axis: one tick every 45° of bearing, SW on the anchor summit
anchor_rows = summits[summits[PEAK] == ANCHOR]
anchor_x = anchor_rows[ANGLE].iloc[0] if len(anchor_rows) else x_min + (x_max - x_min) / 3
ax.set_xticks(anchor_x + (np.arange(len(COMPASS)) - 1) * COMPASS_STEP, COMPASS, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.6, color=INK)
fig.tight_layout(pad=0.8)

# Peak labels on a ladder of vertical levels. A search picks one level per summit so that no label
# meets another label, a leader line or the ridge, judged on the rendered text extents.
label_levels = top_peak * np.linspace(0.95, 1.12, 8)
renderer = fig.canvas.get_renderer()
labels = []  # (peak, bearing, elevation, text artist, half-width in degrees, height in metres)
for name, pos, elev in summits[[PEAK, ANGLE, ELEVATION]].itertuples(index=False):
    if name == ANCHOR:
        weight, color, alpha, lw, fsize = "bold", INK, 0.85, 1.2, 10
    elif elev in top_elevations:
        weight, color, alpha, lw, fsize = "semibold", INK_SOFT, 0.65, 0.9, 9
    else:
        weight, color, alpha, lw, fsize = "regular", INK_SOFT, 0.45, 0.7, 8
    text = ax.text(
        pos,
        label_levels[0],
        f"{name}\n{elev:,.0f} m",
        ha="center",
        va="bottom",
        fontsize=fsize,
        fontweight=weight,
        color=color,
        linespacing=1.3,
        zorder=5,
    )
    box = text.get_window_extent(renderer).transformed(ax.transData.inverted())
    labels.append((pos, elev, text, box.width / 2, box.height, color, alpha, lw))

PAD_X, PAD_Y = 0.3, 0.004 * top_peak  # clearance around a label: degrees of bearing, metres
n_lab, n_lev = len(labels), len(label_levels)
x_pos = np.array([lab[0] for lab in labels])
half_w = np.array([lab[3] for lab in labels]) + PAD_X
lab_h = np.array([lab[4] for lab in labels]) + 2 * PAD_Y
# An option is a level and a side: centred on its leader, or shifted left or right so the leader meets
# the label near its end. Option o = level index * 3 + side index.
SIDE = np.array([0.0, -0.8, 0.8])
n_opt = n_lev * 3
opt_level = label_levels[np.arange(n_opt) // 3]
opt_side = SIDE[np.arange(n_opt) % 3]
centre = x_pos[:, None] + opt_side[None, :] * half_w[:, None]  # label centre per summit and option
# clear[i, o]: the label sits above the ridge under its whole width
clear = np.zeros((n_lab, n_opt), dtype=bool)
for i in range(n_lab):
    for o in range(n_opt):
        under = df.loc[df[ANGLE].between(centre[i, o] - half_w[i], centre[i, o] + half_w[i]), ELEVATION].max()
        clear[i, o] = opt_level[o] - PAD_Y > under + 60
# clash[i, j, o, p]: summit i with option o meets summit j with option p (label on label,
# or a leader line through a label)
clash = np.zeros((n_lab, n_lab, n_opt, n_opt), dtype=bool)
for i in range(n_lab):
    for j in range(i):
        for o in range(n_opt):
            for p in range(n_opt):
                lo_i, lo_j = opt_level[o] - PAD_Y, opt_level[p] - PAD_Y
                boxes_meet = (
                    abs(centre[i, o] - centre[j, p]) < half_w[i] + half_w[j]
                    and lo_i < lo_j + lab_h[j]
                    and lo_j < lo_i + lab_h[i]
                )
                i_through_j = abs(x_pos[i] - centre[j, p]) < half_w[j] and opt_level[o] - 50 > lo_j
                j_through_i = abs(x_pos[j] - centre[i, o]) < half_w[i] and opt_level[p] - 50 > lo_i
                clash[i, j, o, p] = boxes_meet or i_through_j or j_through_i

# Depth-first search left to right for the first assignment without a clash
assign, tried = [], [0]
while len(assign) < n_lab and tried:
    i, o = len(assign), tried[-1]
    while o < n_opt and (not clear[i, o] or any(clash[i, j, o, assign[j]] for j in range(i))):
        o += 1
    if o < n_opt:
        tried[-1] = o + 1
        assign.append(o)
        tried.append(0)
    else:
        tried.pop()
        if assign:
            assign.pop()
if len(assign) < n_lab:  # no clash-free assignment: centred labels cycling through the levels
    assign = [(i % n_lev) * 3 for i in range(n_lab)]

for i, (pos, elev, text, _, _, color, alpha, lw) in enumerate(labels):
    text.set_position((centre[i, assign[i]], opt_level[assign[i]]))
    ax.plot([pos, pos], [elev + 20, opt_level[assign[i]] - 50], color=color, linewidth=lw, alpha=alpha, zorder=4)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
