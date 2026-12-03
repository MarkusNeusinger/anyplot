""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-03
"""

import os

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
BRAND = "#009E73"  # Imprint palette position 1 — ridgeline edge
SILHOUETTE = "#10332B"  # dark solid fill (deep green-black) below the ridgeline, read against the sky in both themes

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
ANCHOR_PEAK = "Matterhorn"  # the summit the panorama is anchored on (spec: focal point)
LABEL_LEVELS = 8  # staggered label rows available
LABEL_GAP = 3.0  # minimum free bearing between two labels on one row, in degrees
CHAR_HALF_WIDTH = 0.8  # half the width of one label character, in degrees of bearing

ANGLE = "Compass bearing"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak
SUMMIT = "Summit"  # role: extra

# Data: replace this block with your own skyline table, for example df = pd.read_csv("skyline.csv")
# Wallis (Valais, Switzerland) panorama from Gornergrat, west → east sweep. `df` is the skyline
# (one row per sample); the summits to annotate (name, angle, elevation) are marked on the sample nearest each apex.
# left_slope / right_slope: angular half-width (degrees) per unit drop on each flank; smaller = steeper.
# The Matterhorn gets very narrow slopes so it pierces the ridgeline like the iconic spike.
np.random.seed(42)
summits = pd.DataFrame(
    [
        ("Weisshorn", 10.0, 4506, 5.0, 7.0),
        ("Zinalrothorn", 22.0, 4221, 4.0, 5.5),
        ("Ober Gabelhorn", 32.0, 4063, 6.5, 4.5),
        ("Dent Blanche", 44.0, 4358, 5.5, 7.0),
        ("Matterhorn", 62.0, 4478, 2.8, 2.0),
        ("Breithorn", 82.0, 4164, 8.5, 6.5),
        ("Pollux", 92.0, 4092, 3.5, 4.5),
        ("Castor", 99.0, 4223, 3.5, 3.0),
        ("Liskamm", 110.0, 4527, 8.0, 5.5),
        ("Dufourspitze", 124.0, 4634, 6.5, 5.0),
        ("Strahlhorn", 142.0, 4190, 5.5, 6.0),
        ("Rimpfischhorn", 152.0, 4199, 4.0, 5.5),
        ("Allalinhorn", 161.0, 4027, 5.5, 4.0),
        ("Alphubel", 171.0, 4206, 6.0, 4.5),
        ("Täschhorn", 181.0, 4491, 4.5, 3.5),
        ("Dom", 191.0, 4545, 4.0, 5.5),
    ],
    columns=[PEAK, ANGLE, ELEVATION, "left_slope", "right_slope"],
)

# Skyline = upper envelope of piecewise-linear tent functions over an undulating valley floor.
# tent = h * max(0, 1 - left_dist - right_dist): exactly one distance is nonzero per sample,
# so every apex is sharp and saddles dip to the valley floor beyond slope * 1 degree.
sample_angles = np.linspace(0.0, 200.0, 1800)
valley_floor = 2950 + 90 * np.sin(sample_angles * np.pi / 95.0 + 0.4) + 55 * np.cos(sample_angles * np.pi / 47.0 + 1.1)
ridge = np.copy(valley_floor)
for _, row in summits.iterrows():
    floor_at_peak = valley_floor[np.argmin(np.abs(sample_angles - row[ANGLE]))]
    left_dist = np.clip((row[ANGLE] - sample_angles) / row["left_slope"], 0.0, None)
    right_dist = np.clip((sample_angles - row[ANGLE]) / row["right_slope"], 0.0, None)
    tent = (row[ELEVATION] - floor_at_peak) * np.maximum(0.0, 1.0 - left_dist - right_dist)
    ridge = np.maximum(ridge, valley_floor + tent)

# Rocky texture along the ridgeline, tapered toward the panorama edges
texture = (
    20 * np.sin(sample_angles * 1.7 + 0.3)
    + 12 * np.sin(sample_angles * 3.1 + 1.7)
    + np.random.normal(0, 9, size=sample_angles.shape)
)
edge_taper = np.clip(sample_angles / 6, 0, 1) * np.clip((200 - sample_angles) / 6, 0, 1)
ridge = ridge + texture * edge_taper
apex_idx = np.array([np.argmin(np.abs(sample_angles - angle)) for angle in summits[ANGLE]])
ridge[apex_idx] = summits[ELEVATION]  # each apex sits at its stated elevation
peak_names = np.full(len(ridge), None, dtype=object)
peak_names[apex_idx] = summits[PEAK]
df = pd.DataFrame({ANGLE: sample_angles, ELEVATION: ridge, PEAK: peak_names, SUMMIT: pd.notna(peak_names)})

# Plot
peaks = df[df[SUMMIT]].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Label rows: a peak is centred on its leader on the lowest row that fits, else left- or right-aligned
# to the leader, where its label clears every placed label and no leader runs through a label text
peak_angles = peaks[ANGLE].to_numpy()
half_widths = peaks[PEAK].str.len().to_numpy() * CHAR_HALF_WIDTH + 0.2
ALIGN_SPANS = {"center": (-1.0, 1.0), "left": (0.0, 2.0), "right": (-2.0, 0.0)}  # label extent in half-widths
label_levels = np.zeros(len(peaks), dtype=int)
label_align = ["center"] * len(peaks)
label_lo = peak_angles - half_widths
label_hi = peak_angles + half_widths
for i in range(1, len(peaks)):
    placed = False
    for align, (span_lo, span_hi) in ALIGN_SPANS.items():
        for lvl in range(LABEL_LEVELS):
            lo = peak_angles[i] + span_lo * half_widths[i]
            hi = peak_angles[i] + span_hi * half_widths[i]
            clear = True
            for j in range(i):
                if label_levels[j] == lvl:
                    clear = clear and (hi + LABEL_GAP < label_lo[j] or lo - LABEL_GAP > label_hi[j])
                elif label_levels[j] < lvl:
                    clear = clear and not (label_lo[j] <= peak_angles[i] <= label_hi[j])  # leader i through label j
                else:
                    clear = clear and not (lo <= peak_angles[j] <= hi)  # leader j through label i
            if clear:
                label_levels[i], label_align[i], label_lo[i], label_hi[i] = lvl, align, lo, hi
                placed = True
                break
        if placed:
            break
    if not placed:
        label_levels[i] = i % LABEL_LEVELS

x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
y_floor = np.floor(df[ELEVATION].min() / 500) * 500
label_base_y = df[ELEVATION].max() + 250
label_stagger = 260
y_top = label_base_y + label_levels.max(initial=0) * label_stagger + 350

# Dusk sky gradient above the ridgeline; the silhouette (zorder=2) covers everything below it.
sky_colors = (
    ["#FDDCB0", "#E8A870", "#A8C8E0"]  # warm amber → golden → soft sky blue
    if THEME == "light"
    else ["#6B2040", "#2A1860", "#0A1428"]  # magenta-purple → indigo → near-black
)
sky_cmap = LinearSegmentedColormap.from_list("sky_dusk", sky_colors)
sky_arr = np.linspace(0, 1, 256).reshape(-1, 1)
sky_alpha = 0.9 if THEME == "light" else 0.6
ax.imshow(
    sky_arr,
    aspect="auto",
    cmap=sky_cmap,
    origin="lower",
    extent=[x_min, x_max, y_floor, y_top],
    zorder=0,
    alpha=sky_alpha,
)

# Filled mountain silhouette + crisp ridgeline edge via sns.lineplot
ax.fill_between(df[ANGLE], df[ELEVATION], y_floor, color=SILHOUETTE, alpha=1.0, linewidth=0, zorder=2)
sns.lineplot(data=df, x=ANGLE, y=ELEVATION, color=BRAND, linewidth=1.6, ax=ax, legend=False, zorder=2)

# Peak labels (name on top, elevation below) with semi-transparent leader lines
for i, row in peaks.iterrows():
    is_anchor = row[PEAK] == ANCHOR_PEAK
    label_y = label_base_y + label_levels[i] * label_stagger
    elev_y = label_y - 130
    ax.plot(
        [row[ANGLE], row[ANGLE]], [row[ELEVATION], elev_y - 30], color=INK_SOFT, linewidth=0.8, alpha=0.55, zorder=3
    )
    ax.text(
        row[ANGLE],
        label_y,
        row[PEAK],
        fontsize=9 if is_anchor else 8,
        fontweight="semibold" if is_anchor else "regular",
        color=INK,
        ha=label_align[i],
        va="bottom",
        zorder=4,
    )
    ax.text(
        row[ANGLE],
        elev_y,
        f"{int(row[ELEVATION])} m",
        fontsize=8,
        color=INK_MUTED,
        ha=label_align[i],
        va="bottom",
        zorder=4,
    )

# Anchor summit marker — open circle at the summit via sns.scatterplot
anchor = peaks.loc[peaks[PEAK] == ANCHOR_PEAK]
sns.scatterplot(
    data=anchor,
    x=ANGLE,
    y=ELEVATION,
    s=90,
    color=PAGE_BG,
    edgecolor=BRAND,
    linewidth=2.0,
    ax=ax,
    zorder=6,
    legend=False,
)

# Axes style
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_floor, y_top)
ax.set_xlabel(ANGLE, fontsize=10, color=INK)
ax.set_ylabel(ELEVATION, fontsize=10, color=INK)
ax.set_title(
    "area-mountain-panorama · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)

# Compass labels at quarter sweeps; y ticks only up to the highest summit, below the label zone
ax.set_xticks(np.linspace(x_min, x_max, 5))
ax.set_xticklabels(["W", "SW", "S", "SE", "E"])
ax.set_yticks(np.arange(y_floor, df[ELEVATION].max(), 500))
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT, length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT, length=0)

sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

fig.subplots_adjust(left=0.09, right=0.97, top=0.91, bottom=0.11)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
