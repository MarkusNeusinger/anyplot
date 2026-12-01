"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import sys


# Prevent this file from shadowing the installed matplotlib package on sys.path
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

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

# Imprint palette: position 1 is the brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LABEL_CROWDING_KM = 15  # landmarks closer than this share of the transect stagger their labels

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start"  # role: start_name
END_NAME = "End"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Alpine hiking trail profile (120 km), 480 samples; landmarks are named samples
rng = np.random.default_rng(42)
n_samples = 480
km = np.linspace(0, 120, n_samples)
terrain = np.full(n_samples, 1200.0)
terrain += 600 * np.exp(-((km - 25) ** 2) / 80)
terrain += 900 * np.exp(-((km - 55) ** 2) / 120)
terrain += 450 * np.exp(-((km - 85) ** 2) / 60)
terrain += 700 * np.exp(-((km - 105) ** 2) / 90)
terrain += 200 * np.sin(km * 0.15) * np.exp(-((km - 40) ** 2) / 300)
terrain += 150 * np.cos(km * 0.25)
terrain += np.cumsum(rng.normal(0, 1.5, n_samples))
terrain = np.maximum(terrain, 800)
landmarks = {
    "Bergdorf": 0,
    "Sonnalm": 18,
    "Hoher Kamm": 28,
    "Talbach": 42,
    "Gipfelkreuz": 55,
    "Seefeld Hut": 72,
    "Felsgrat": 88,
    "Alpstadt": 120,
}
landmark_names = np.full(n_samples, None, dtype=object)
for place, at_km in landmarks.items():
    landmark_names[np.argmin(np.abs(km - at_km))] = place
df = pd.DataFrame(
    {DISTANCE: km, ELEVATION: terrain, START_NAME: "Bergdorf", END_NAME: "Alpstadt", LANDMARK: landmark_names}
)

# Plot: reads only df and the constants above
distance = df[DISTANCE].to_numpy()
elevation = df[ELEVATION].to_numpy()
span = np.nanmax(elevation) - np.nanmin(elevation)
y_min = np.nanmin(elevation) - 0.12 * span
y_max = np.nanmax(elevation)
x_min, x_max = np.nanmin(distance), np.nanmax(distance)
marks = df.dropna(subset=[LANDMARK]).reset_index(drop=True)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Gradient fill — terrain silhouette (imprint_seq: brand green → blue)
cmap = LinearSegmentedColormap.from_list("imprint_seq", [IMPRINT_PALETTE[0], IMPRINT_PALETTE[2]])
y_levels = np.linspace(y_min, y_max, 200)
for i in range(len(y_levels) - 1):
    clipped = np.clip(elevation, y_levels[i], y_levels[i + 1])
    ax.fill_between(distance, y_levels[i], clipped, color=cmap(i / (len(y_levels) - 2)), alpha=0.9, linewidth=0)

# Profile line — brand green primary data element
ax.plot(distance, elevation, color=IMPRINT_PALETTE[0], linewidth=2.5, zorder=3)

# Landmarks: start and end labels sit inward of their ends; crowded neighbours alternate in height
raised = False
previous_km = -np.inf
for k, row in marks.iterrows():
    d, e = row[DISTANCE], row[ELEVATION]
    is_start, is_end = k == 0, k == len(marks) - 1
    raised = (not raised) if d - previous_km < LABEL_CROWDING_KM and not is_start else False
    previous_km = d
    ha = "left" if is_start else "right" if is_end else "center"
    dx = 6 if is_start else -6 if is_end else 0
    dy = 34 if raised else 12
    ax.plot([d, d], [y_min, e], color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.4, zorder=2)
    ax.plot(d, e, "o", color=INK, markersize=7, zorder=4, markeredgecolor=PAGE_BG, markeredgewidth=1)
    ax.annotate(
        f"{row[LANDMARK]}\n{round(e):d} m",
        xy=(d, e),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=9,
        fontweight="bold",
        ha=ha,
        va="bottom",
        color=INK,
    )

# Style
title = "Alpine Trail Profile · area-elevation-profile · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_xlabel(DISTANCE, fontsize=10, color=INK)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max + 0.3 * span)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
fig.subplots_adjust(left=0.09, right=0.98, top=0.91, bottom=0.12)

# Vertical exaggeration: on-paper metres per metre of height over the same for width, from the drawn axes
box = ax.get_position()
x_scale = box.width * fig.get_figwidth() / ((x_max - x_min) * 1000)
y_scale = box.height * fig.get_figheight() / (ax.get_ylim()[1] - ax.get_ylim()[0])
ax.text(
    0.99,
    0.02,
    f"Vertical exaggeration ≈ {y_scale / x_scale:.0f}×",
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
