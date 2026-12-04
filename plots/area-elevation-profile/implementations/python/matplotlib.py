""" anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 92/100 | Updated: 2026-12-04
"""

import os
import sys


# Prevent this file from shadowing the installed matplotlib package on sys.path
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

import matplotlib.patheffects as pe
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the brand green of the profile line
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq (fields stops): the terrain fill colors a field, so it takes the fields ramp of the theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# An Alpine hiking trail of 120 km sampled 480 times; the first and last landmark are the start and end names.
np.random.seed(42)
num_points = 480
distance = np.linspace(0, 120, num_points)

# Build realistic terrain with multiple peaks and valleys
elevation = 1200 + np.zeros(num_points)
elevation += 600 * np.exp(-((distance - 25) ** 2) / 80)
elevation += 900 * np.exp(-((distance - 55) ** 2) / 120)
elevation += 450 * np.exp(-((distance - 85) ** 2) / 60)
elevation += 700 * np.exp(-((distance - 105) ** 2) / 90)
elevation += 200 * np.sin(distance * 0.15) * np.exp(-((distance - 40) ** 2) / 300)
elevation += 150 * np.cos(distance * 0.25)
elevation += np.cumsum(np.random.normal(0, 1.5, num_points))
elevation = np.maximum(elevation, 800)

# Landmarks: (name, approximate km, snap to the local "max" or "min", reach in km); summits and the valley
# are placed on the sample that really is the local extreme, huts and towns stay where they are
landmark_plan = [
    ("Bergdorf", 0, None, 0),
    ("Sonnalm", 18, None, 0),
    ("Hoher Kamm", 28, "max", 3),
    ("Talbach", 42, "min", 4),
    ("Gipfelkreuz", 55, "max", 4),
    ("Seefeld Hut", 72, None, 0),
    ("Felsgrat", 88, "max", 4),
    ("Alpstadt", 120, None, 0),
]
landmark = np.full(num_points, None, dtype=object)
for name, km, snap, reach in landmark_plan:
    idx = int(np.argmin(np.abs(distance - km)))
    if snap:
        near = np.flatnonzero(np.abs(distance - km) <= reach)
        idx = near[np.argmax(elevation[near]) if snap == "max" else np.argmin(elevation[near])]
    landmark[idx] = name

df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        START_NAME: landmark_plan[0][0],
        END_NAME: landmark_plan[-1][0],
        LANDMARK: landmark,
    }
)

# Plot
x_lo, x_hi = df[DISTANCE].min(), df[DISTANCE].max()
y_min = np.floor((df[ELEVATION].min() - 200) / 100) * 100
y_max = df[ELEVATION].max()
landmarks = df[df[LANDMARK].notna()]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.09, right=0.98, top=0.91, bottom=0.12)
ax.set_xlim(x_lo, x_hi)
ax.set_ylim(y_min, y_max + 0.32 * (y_max - y_min))

# Terrain silhouette: one elevation gradient (imprint_seq) clipped to the area under the profile
terrain = ax.fill_between(df[DISTANCE], y_min, df[ELEVATION], facecolor="none", edgecolor="none")
gradient = ax.imshow(
    np.linspace(0, 1, 256)[:, None],
    cmap=imprint_seq,
    origin="lower",
    aspect="auto",
    extent=[x_lo, x_hi, y_min, y_max],
    zorder=1,
)
gradient.set_clip_path(terrain.get_paths()[0], ax.transData)

# Profile line: brand green, with a page-colored halo so it stays visible where the fill is green too
ax.plot(
    df[DISTANCE],
    df[ELEVATION],
    color=IMPRINT_PALETTE[0],
    linewidth=2.0,
    zorder=3,
    path_effects=[pe.withStroke(linewidth=3.6, foreground=PAGE_BG)],
)

# Geometry of the axes in inches, to size labels and to state the vertical exaggeration
fig_w, fig_h = fig.get_size_inches()
ax_w_in = ax.get_position().width * fig_w
ax_h_in = ax.get_position().height * fig_h
y_lo_lim, y_hi_lim = ax.get_ylim()
km_per_in = (x_hi - x_lo) / ax_w_in
m_per_in = (y_hi_lim - y_lo_lim) / ax_h_in
exaggeration = (ax_h_in / (y_hi_lim - y_lo_lim)) / (ax_w_in / ((x_hi - x_lo) * 1000))

# Landmark labels sit above the terrain under their own span; the highest landmark is the focal summit
summit = landmarks[ELEVATION].idxmax()
first, last = landmarks.index[0], landmarks.index[-1]
placed = []  # (x_start, x_end, y_bottom, y_top) of every label already set
for i, row in landmarks.iterrows():
    d, e = row[DISTANCE], row[ELEVATION]
    text = f"{row[LANDMARK]}\n{e:.0f} m"
    size = 11 if i == summit else 9
    align = {first: 0.0, last: 1.0}.get(i, 0.5)  # share of the label that lies left of its landmark
    ha = ("left", "center", "right")[int(align * 2)]
    width_km = max(len(line) for line in text.split("\n")) * 0.095 * size / 9 * km_per_in
    x0 = d - align * width_km
    x1 = x0 + width_km
    height_m = 2 * size * 1.25 / 72 * m_per_in
    under = df[(df[DISTANCE] >= x0) & (df[DISTANCE] <= x1)][ELEVATION].max()
    bottom = max(under, e) + 0.14 * m_per_in + (0.3 * m_per_in if i == summit else 0)
    moved = True
    while moved:
        moved = False
        for px0, px1, pb, pt in placed:
            if x0 < px1 and x1 > px0 and bottom < pt + 0.05 * m_per_in and bottom + height_m > pb:
                bottom = pt + 0.08 * m_per_in
                moved = True
    placed.append((x0, x1, bottom, bottom + height_m))

    ax.plot([d, d], [y_min, bottom], color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.4, zorder=2)
    ax.plot(d, e, "o", color=INK, markersize=6 if i == summit else 5, zorder=4, markeredgecolor=PAGE_BG)
    ax.annotate(
        text,
        xy=(d, bottom),
        xytext=((1 - 2 * align) * 5, 0),
        textcoords="offset points",
        fontsize=size,
        fontweight="bold",
        ha=ha,
        va="bottom",
        color=INK,
        zorder=5,
        bbox={"boxstyle": "square,pad=0.1", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.75},
    )

# Style
title = "Alpine Trail Profile · area-elevation-profile · python · matplotlib · anyplot.ai"
title_len = len(title)
title_fontsize = max(8, round(12 * 67 / title_len)) if title_len > 67 else 12
ax.set_xlabel(DISTANCE, fontsize=10, color=INK)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)

# Vertical exaggeration note, computed from the drawn axes
ax.text(
    0.99,
    0.02,
    f"Vertical exaggeration ≈ {exaggeration:.0f}×",
    transform=ax.transAxes,
    fontsize=8,
    ha="right",
    va="bottom",
    color=INK_MUTED,
    fontstyle="italic",
    bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.85},
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
