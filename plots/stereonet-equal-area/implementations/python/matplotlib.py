"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series is brand green; geological feature types are abstract
# so the canonical order applies (the first feature type is the primary focus and keeps slot 1).
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]  # one marker shape per feature type, in order
CONTOUR_SIGMAS = [2, 4, 6, 8, 10]  # Kamb contour levels, in standard deviations above a uniform distribution

# Columns: set these to your table's column names
STRIKE = "Strike (°)"  # role: strike
DIP = "Dip (°)"  # role: dip
DIP_DIRECTION = "Dip direction (°)"  # role: dip_direction
FEATURE = "Feature type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)
df = pd.concat(
    [
        pd.DataFrame(
            {
                STRIKE: np.random.normal(mean_strike, spread_strike, n) % 360,
                DIP: np.clip(np.random.normal(mean_dip, spread_dip, n), 2, 88),
                FEATURE: name,
            }
        )
        for name, n, mean_strike, spread_strike, mean_dip, spread_dip in [
            ("Bedding", 30, 45, 12, 30, 8),
            ("Joint", 25, 300, 10, 72, 7),
            ("Fault", 20, 185, 15, 58, 10),
        ]
    ],
    ignore_index=True,
)
df[DIP_DIRECTION] = (df[STRIKE] + 90) % 360

# Plot
df = df.dropna(subset=[STRIKE, DIP])
features = list(df[FEATURE].unique())
colors = {feat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, feat in enumerate(features)}
markers = {feat: MARKERS[i % len(MARKERS)] for i, feat in enumerate(features)}

# Poles to planes in equal-area (Schmidt) projection: the lower-hemisphere pole lies opposite
# the dip direction (strike + 90), i.e. at trend strike + 270, at radius sqrt(2) * sin(dip / 2)
strike_rad = np.deg2rad(df[STRIKE].to_numpy())
dip_rad = np.deg2rad(df[DIP].to_numpy())
pole_trend_rad = (strike_rad + 3 * np.pi / 2) % (2 * np.pi)
pole_r = np.sqrt(2) * np.sin(dip_rad / 2)

# Pole unit vectors on the lower hemisphere (East, North, Down) for density estimation
pole_vx = np.sin(dip_rad) * np.sin(pole_trend_rad)
pole_vy = np.sin(dip_rad) * np.cos(pole_trend_rad)
pole_vz = np.cos(dip_rad)

# Square canvas (6 x 6 in @ 400 dpi = 2400 x 2400 px)
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax = fig.add_subplot(111, projection="polar")
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.set_facecolor(PAGE_BG)

# Density contours from a spherical Gaussian kernel over the pole data
theta_grid = np.linspace(0, 2 * np.pi, 150)
r_grid = np.linspace(0.02, 0.98, 75)
THETA, R = np.meshgrid(theta_grid, r_grid)
colat_grid = 2 * np.arcsin(np.clip(R / np.sqrt(2), 0, 1))
gx = np.sin(colat_grid) * np.sin(THETA)
gy = np.sin(colat_grid) * np.cos(THETA)
gz = np.cos(colat_grid)

# Kamb counting: points inside a counting circle of area fraction A around each grid node,
# contoured in standard deviations above the count expected for a uniform distribution
n_poles = len(df)
kamb_area = 9 / (n_poles + 9)
counts = np.zeros(THETA.shape)
for j in range(n_poles):
    cos_dist = gx * pole_vx[j] + gy * pole_vy[j] + gz * pole_vz[j]
    counts += cos_dist >= 1 - kamb_area
expected = n_poles * kamb_area
Z = (counts - expected) / np.sqrt(n_poles * kamb_area * (1 - kamb_area))

# Contour lines only, in neutral ink, so they read apart from the feature-type colors
cs = ax.contour(
    THETA, R, Z, levels=CONTOUR_SIGMAS, colors=INK_SOFT, linewidths=np.linspace(0.8, 2.0, len(CONTOUR_SIGMAS)), zorder=1
)
ax.clabel(cs, fmt=lambda v: f"{v:.0f}σ", fontsize=8, inline=True)

# Great circles per feature type — bold mean plane + a representative subset.
# Vectorised inline over the small set so no helper function is needed.
t_param = np.linspace(0, np.pi, 180)
for i, feat in enumerate(features):
    color = colors[feat]
    strikes = df.loc[df[FEATURE] == feat, STRIKE].to_numpy()
    dips = df.loc[df[FEATURE] == feat, DIP].to_numpy()
    primary = i == 0  # the first feature type is the focus: bolder circles
    gc_alpha = 0.55 if primary else 0.30
    gc_lw = 1.6 if primary else 0.9
    mean_strike = (
        np.degrees(np.arctan2(np.mean(np.sin(np.deg2rad(strikes))), np.mean(np.cos(np.deg2rad(strikes))))) % 360
    )
    mean_dip = np.mean(dips)
    idx = np.linspace(0, len(strikes) - 1, 4, dtype=int)
    gc_strikes = np.concatenate([[mean_strike], strikes[idx]])
    gc_dips = np.concatenate([[mean_dip], dips[idx]])

    alpha = np.deg2rad(gc_strikes)[:, None]
    delta = np.deg2rad(gc_dips)[:, None]
    px = np.cos(t_param) * np.sin(alpha) + np.sin(t_param) * np.cos(alpha) * np.cos(delta)
    py = np.cos(t_param) * np.cos(alpha) - np.sin(t_param) * np.sin(alpha) * np.cos(delta)
    pz = np.sin(t_param) * np.sin(delta)
    trend = np.arctan2(px, py)
    plunge = np.arctan2(pz, np.hypot(px, py))
    r_gc = np.sqrt(2) * np.sin((np.pi / 2 - plunge) / 2)

    # Mean plane (bold), then representative planes (thin)
    ax.plot(trend[0], r_gc[0], color=color, alpha=gc_alpha + 0.25, linewidth=gc_lw + 0.9, zorder=3)
    segments = [np.column_stack([trend[k], r_gc[k]]) for k in range(1, len(gc_strikes))]
    ax.add_collection(LineCollection(segments, colors=color, alpha=gc_alpha, linewidths=gc_lw, zorder=2))

# Poles as scatter points with distinct markers per feature type
for i, feat in enumerate(features):
    mask = (df[FEATURE] == feat).to_numpy()
    ax.scatter(
        pole_trend_rad[mask],
        pole_r[mask],
        c=colors[feat],
        s=170 if i == 0 else 110,
        marker=markers[feat],
        edgecolors=PAGE_BG,
        linewidth=1.0,
        label=f"{feat} poles",
        zorder=5,
        path_effects=[pe.withStroke(linewidth=2.2, foreground=PAGE_BG)],
    )

# Style — perimeter degree ticks every 10°, labels at 30° with bold cardinals
ax.set_rlim(0, 1)
ax.set_rticks([])
theta_ticks = np.arange(0, 360, 10)
ax.set_xticks(np.deg2rad(theta_ticks))
tick_labels = []
for d in theta_ticks:
    if d == 0:
        tick_labels.append("N")
    elif d == 90:
        tick_labels.append("E")
    elif d == 180:
        tick_labels.append("S")
    elif d == 270:
        tick_labels.append("W")
    elif d % 30 == 0:
        tick_labels.append(f"{d}°")
    else:
        tick_labels.append("")
ax.set_xticklabels(tick_labels, fontsize=9, color=INK_SOFT)

# Emphasise the cardinal direction labels
for label in ax.get_xticklabels():
    if label.get_text() in ("N", "E", "S", "W"):
        label.set_fontsize(14)
        label.set_fontweight("bold")
        label.set_color(INK)
        label.set_path_effects([pe.withStroke(linewidth=2, foreground=PAGE_BG)])
ax.grid(True, alpha=0.15, linewidth=0.5, color=INK)

# Primitive circle (the horizontal plane)
circle_theta = np.linspace(0, 2 * np.pi, 300)
ax.plot(circle_theta, np.ones_like(circle_theta), color=INK, linewidth=2.0, zorder=4)

# Legend in one row below the net, clear of the primitive and its degree labels
handles, labels = ax.get_legend_handles_labels()
handles.append(Line2D([], [], color=INK_SOFT, linewidth=1.4))
labels.append("Kamb density (σ above uniform)")
legend = ax.legend(
    handles,
    labels,
    loc="upper center",
    bbox_to_anchor=(0.5, -0.07),
    ncol=2,
    title=FEATURE,
    title_fontsize=9,
    fontsize=9,
    framealpha=0.95,
    fancybox=True,
    markerscale=1.1,
    borderpad=0.8,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.8)
plt.setp(legend.get_title(), color=INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

ax.set_title(
    "stereonet-equal-area · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", pad=10, color=INK
)

# Save — square canvas, no bbox_inches="tight" (it would shave the canvas off-target)
fig.subplots_adjust(left=0.07, right=0.93, top=0.87, bottom=0.19)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
