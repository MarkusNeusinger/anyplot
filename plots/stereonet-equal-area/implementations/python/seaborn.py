"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-16
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order (abstract feature types, no semantic cue)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Marker shape per feature type, in order of appearance (redundant encoding for color-vision safety)
MARKER_SHAPES = ["o", "s", "D", "^", "P", "X", "v", "*"]

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK, "font.family": "DejaVu Sans"},
)

# Columns: set these to your table's column names
STRIKE = "Strike (deg)"  # role: strike
DIP = "Dip (deg)"  # role: dip
DIP_DIRECTION = "Dip direction (deg)"  # role: dip_direction
FEATURE_TYPE = "Feature Type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# (field measurements from a geological mapping campaign)
np.random.seed(42)
groups = [
    ("Bedding", 40, 45, 8, 35, 5),
    ("Joint Set 1", 30, 315, 10, 75, 8),
    ("Joint Set 2", 25, 90, 12, 60, 10),
    ("Fault", 15, 180, 15, 70, 10),
]
df = pd.concat(
    [
        pd.DataFrame(
            {
                STRIKE: np.random.normal(strike, strike_sd, n) % 360,
                DIP: np.clip(np.random.normal(dip, dip_sd, n), 1, 89),
                FEATURE_TYPE: name,
            }
        )
        for name, n, strike, strike_sd, dip, dip_sd in groups
    ],
    ignore_index=True,
)
df[DIP_DIRECTION] = (df[STRIKE] + 90) % 360

# Plot: reads only df and the constants above
feature_names = list(df[FEATURE_TYPE].unique())
palette_dict = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(feature_names)}
marker_map = {name: MARKER_SHAPES[i % len(MARKER_SHAPES)] for i, name in enumerate(feature_names)}

# Equal-area projection: pole trend is opposite the dip direction; pole plunge is 90 - dip
pole_trend_rad = np.radians((df[DIP_DIRECTION] + 180) % 360)
pole_r = np.sqrt(2) * np.sin(np.radians(df[DIP]) / 2)
df["pole_x"] = pole_r * np.sin(pole_trend_rad)
df["pole_y"] = pole_r * np.cos(pole_trend_rad)

# Scale marker size by dip angle for visual hierarchy (steeper dips = larger markers)
df["marker_size"] = 80 + (df[DIP] / 90) * 120

# Square canvas: 6 x 6 in @ dpi=400 -> 2400 x 2400 px (hard contract)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_aspect("equal")

# Subtle outer glow ring for depth
for ring_r, ring_alpha in [(1.02, 0.05), (1.04, 0.025)]:
    glow = plt.Circle((0, 0), ring_r, fill=False, color=INK_SOFT, linewidth=0.4, alpha=ring_alpha)
    ax.add_patch(glow)

# Primitive circle with refined styling (elevated surface lifts the net off the page)
theta_circle = np.linspace(0, 2 * np.pi, 300)
ax.fill(np.sin(theta_circle), np.cos(theta_circle), color=ELEVATED_BG, zorder=0)
ax.plot(np.sin(theta_circle), np.cos(theta_circle), color=INK, linewidth=1.2, zorder=4)

# Grid: small circles (constant plunge)
for plunge_deg in range(10, 90, 10):
    r = np.sqrt(2) * np.sin((np.pi / 2 - np.radians(plunge_deg)) / 2)
    grid_circle = plt.Circle(
        (0, 0), r, fill=False, color=INK, alpha=0.15, linewidth=0.4, linestyle=(0, (5, 5)), zorder=1
    )
    ax.add_patch(grid_circle)

# Grid: great circles for N-S and E-W reference planes
for ref_strike in [0, 90]:
    ref_strike_rad = np.radians(ref_strike)
    for ref_dip in range(10, 90, 10):
        ref_dip_rad = np.radians(ref_dip)
        alpha = np.linspace(0.01, np.pi - 0.01, 150)
        vx = np.cos(alpha) * np.sin(ref_strike_rad) + np.sin(alpha) * np.cos(ref_dip_rad) * np.cos(ref_strike_rad)
        vy = np.cos(alpha) * np.cos(ref_strike_rad) - np.sin(alpha) * np.cos(ref_dip_rad) * np.sin(ref_strike_rad)
        vz = -np.sin(alpha) * np.sin(ref_dip_rad)
        gc_plunge = np.arcsin(np.clip(-vz, -1, 1))
        gc_trend = np.arctan2(vx, vy)
        gc_r = np.sqrt(2) * np.sin((np.pi / 2 - gc_plunge) / 2)
        gc_x = gc_r * np.sin(gc_trend)
        gc_y = gc_r * np.cos(gc_trend)
        ax.plot(gc_x, gc_y, color=INK, alpha=0.15, linewidth=0.4, linestyle=(0, (5, 5)), zorder=1)

# Tick marks every 10 degrees with graduated lengths
for azimuth in range(0, 360, 10):
    az_rad = np.radians(azimuth)
    if azimuth % 90 == 0:
        tick_inner, tick_lw = 0.93, 0.7
    elif azimuth % 30 == 0:
        tick_inner, tick_lw = 0.95, 0.5
    else:
        tick_inner, tick_lw = 0.97, 0.35
    ax.plot(
        [tick_inner * np.sin(az_rad), np.sin(az_rad)],
        [tick_inner * np.cos(az_rad), np.cos(az_rad)],
        color=INK,
        linewidth=tick_lw,
        zorder=4,
    )

# Cardinal direction labels with refined typography
for az, label in [(0, "N"), (90, "E"), (180, "S"), (270, "W")]:
    az_rad = np.radians(az)
    fontsize = 15 if label == "N" else 13
    ax.text(
        1.09 * np.sin(az_rad),
        1.09 * np.cos(az_rad),
        label,
        ha="center",
        va="center",
        fontsize=fontsize,
        fontweight="bold",
        color=INK,
        zorder=6,
    )

# Degree labels every 30 degrees (skip cardinals)
for az in range(30, 360, 30):
    if az in [90, 180, 270]:
        continue
    az_rad = np.radians(az)
    ax.text(
        1.08 * np.sin(az_rad),
        1.08 * np.cos(az_rad),
        f"{az}°",
        ha="center",
        va="center",
        fontsize=10,
        color=INK_MUTED,
        zorder=6,
    )

# Density contours per feature type using seaborn kdeplot with hue
n_collections_before = len(ax.collections)
n_lines_before = len(ax.lines)

sns.kdeplot(
    data=df,
    x="pole_x",
    y="pole_y",
    hue=FEATURE_TYPE,
    hue_order=feature_names,
    palette=[sns.desaturate(palette_dict[n], 0.45) for n in feature_names],
    fill=True,
    levels=5,
    thresh=0.2,
    alpha=0.22,
    bw_adjust=0.7,
    ax=ax,
    zorder=2,
    legend=False,
)
sns.kdeplot(
    data=df,
    x="pole_x",
    y="pole_y",
    hue=FEATURE_TYPE,
    hue_order=feature_names,
    palette=[sns.desaturate(palette_dict[n], 0.6) for n in feature_names],
    levels=5,
    thresh=0.2,
    linewidths=0.5,
    bw_adjust=0.7,
    ax=ax,
    zorder=2,
    legend=False,
)

# Clip density contours to the primitive circle
clip_circle = plt.Circle((0, 0), 1.0, transform=ax.transData, fill=False)
ax.add_patch(clip_circle)
clip_circle.set_visible(False)
for c in ax.collections[n_collections_before:]:
    c.set_clip_path(clip_circle)
for line in ax.lines[n_lines_before:]:
    line.set_clip_path(clip_circle)

# Great circles for representative planes (3 per feature type)
for feature_type in feature_names:
    subset = df[df[FEATURE_TYPE] == feature_type]
    indices = np.linspace(0, len(subset) - 1, min(3, len(subset)), dtype=int)
    for idx in indices:
        row = subset.iloc[idx]
        s_rad = np.radians(row[STRIKE])
        d_rad = np.radians(row[DIP])
        alpha = np.linspace(0.01, np.pi - 0.01, 200)
        vx = np.cos(alpha) * np.sin(s_rad) + np.sin(alpha) * np.cos(d_rad) * np.cos(s_rad)
        vy = np.cos(alpha) * np.cos(s_rad) - np.sin(alpha) * np.cos(d_rad) * np.sin(s_rad)
        vz = -np.sin(alpha) * np.sin(d_rad)
        gc_plunge = np.arcsin(np.clip(-vz, -1, 1))
        gc_trend = np.arctan2(vx, vy)
        gc_r = np.sqrt(2) * np.sin((np.pi / 2 - gc_plunge) / 2)
        gc_x = gc_r * np.sin(gc_trend)
        gc_y = gc_r * np.cos(gc_trend)
        ax.plot(gc_x, gc_y, color=palette_dict[feature_type], linewidth=1.2, alpha=0.6, zorder=3)

# Poles using seaborn scatterplot with hue, shape and size encoding
sns.scatterplot(
    data=df,
    x="pole_x",
    y="pole_y",
    hue=FEATURE_TYPE,
    hue_order=feature_names,
    style=FEATURE_TYPE,
    style_order=feature_names,
    markers=marker_map,
    size="marker_size",
    sizes=(22, 55),
    palette=palette_dict,
    edgecolor=ELEVATED_BG,
    linewidth=0.5,
    alpha=0.9,
    ax=ax,
    zorder=5,
    legend=False,
)

# Style
ax.set_xlim(-1.22, 1.22)
ax.set_ylim(-1.22, 1.22)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xticks([])
ax.set_yticks([])
sns.despine(ax=ax, left=True, bottom=True)

# Build a custom legend with marker shapes matching the plot
handles = []
for ft in feature_names:
    handles.append(
        plt.Line2D(
            [0],
            [0],
            marker=marker_map[ft],
            color="none",
            markerfacecolor=palette_dict[ft],
            markersize=9,
            markeredgecolor=ELEVATED_BG,
            markeredgewidth=0.5,
            label=ft,
        )
    )

legend = ax.legend(
    handles=handles,
    title=FEATURE_TYPE,
    loc="upper left",
    fontsize=9,
    title_fontsize=10,
    framealpha=0.92,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    fancybox=True,
    shadow=False,
    bbox_to_anchor=(-0.02, 1.02),
)
legend.get_title().set_fontweight("semibold")
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

# Measurement count annotation
n_total = len(df)
ax.text(
    0.98,
    -0.02,
    f"n = {n_total} measurements",
    transform=ax.transAxes,
    fontsize=9,
    color=INK_MUTED,
    ha="right",
    va="top",
    style="italic",
)

ax.set_title(
    "stereonet-equal-area · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK, pad=14
)

# Save (no bbox_inches='tight' -> exact 2400 x 2400 px)
fig.subplots_adjust(left=0.04, right=0.96, top=0.93, bottom=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
