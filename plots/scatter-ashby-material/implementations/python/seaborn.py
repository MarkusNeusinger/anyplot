"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# Remove the script's own directory from sys.path so that matplotlib.py (a sibling
# implementation file) does not shadow the installed matplotlib package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.spatial import ConvexHull, QhullError


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants — Ashby guide lines of constant specific stiffness E/ρ (GPa per kg/m³ x 1000 scale)
GUIDE_RATIOS = [0.01, 1.0, 100.0]
HULL_PAD = 1.12  # envelope scale about the family centroid, in log space

# Columns
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)
named_points = {
    "Metals": [(2700, 70), (4500, 115), (7800, 200), (7200, 210), (8900, 130), (8500, 120), (7900, 193)]
    + [(4400, 110), (2800, 73), (7100, 195)],
    "Polymers": [(950, 0.8), (1050, 2.5), (1200, 3.0), (1400, 3.5), (1140, 2.4), (900, 1.3), (1300, 2.8), (1070, 2.0)],
    "Ceramics": [(3980, 380), (2200, 70), (3200, 310), (5700, 200), (2500, 90), (3900, 350), (5000, 170), (2650, 95)],
    "Composites": [(1600, 140), (1900, 45), (1500, 180), (2000, 30), (1550, 70), (1800, 50), (1450, 120), (1700, 60)],
    "Elastomers": [(920, 0.005), (1100, 0.01), (1200, 0.05), (1000, 0.003), (1050, 0.02), (960, 0.008)]
    + [(1150, 0.04), (1250, 0.08)],
    "Foams": [(30, 0.001), (60, 0.01), (120, 0.05), (200, 0.2), (50, 0.005), (100, 0.03), (250, 0.25), (150, 0.08)],
    "Natural Materials": [(500, 12), (700, 14), (400, 8), (200, 1.0), (600, 10), (1200, 18), (350, 5), (800, 15)],
}
# Extra points per family sampled log-uniformly inside (density range, modulus range) up to a count
extra_spec = {
    "Metals": ((2700, 8900), (45, 400), 25),
    "Polymers": ((900, 1500), (0.2, 4.0), 20),
    "Ceramics": ((2200, 6000), (70, 450), 18),
    "Composites": ((1400, 2200), (15, 200), 15),
    "Elastomers": ((900, 1300), (0.002, 0.1), 12),
    "Foams": ((25, 300), (0.001, 0.3), 14),
    "Natural Materials": ((150, 1300), (0.1, 20), 12),
}
rows = []
for family, points in named_points.items():
    (d_lo, d_hi), (m_lo, m_hi), n_total = extra_spec[family]
    n_extra = n_total - len(points)
    extra_d = 10 ** np.random.uniform(np.log10(d_lo), np.log10(d_hi), n_extra)
    extra_m = 10 ** np.random.uniform(np.log10(m_lo), np.log10(m_hi), n_extra)
    points = points + list(zip(extra_d, extra_m, strict=True))
    for i, (d, m) in enumerate(points, start=1):
        rows.append({MATERIAL: f"{family} {i}", FAMILY: family, DENSITY: d, MODULUS: m})
df = pd.DataFrame(rows)

# Plot
LOG_D, LOG_M = "log10 density", "log10 modulus"
df[LOG_D] = np.log10(df[DENSITY])
df[LOG_M] = np.log10(df[MODULUS])

family_order = list(df[FAMILY].unique())
palette = {family: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, family in enumerate(family_order)}

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400, no bbox_inches="tight")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Family envelopes: convex hull of each family, scaled about its centroid so every point sits inside
label_offsets = {
    "Metals": (0.45, 0.45),
    "Ceramics": (-0.35, 0.6),
    "Composites": (0.75, -0.3),
    "Polymers": (0.65, 0.2),
    "Elastomers": (0.85, -0.7),
    "Foams": (-0.75, -0.1),
    "Natural Materials": (-0.95, 0.25),
}
for family in family_order:
    pts = df.loc[df[FAMILY] == family, [LOG_D, LOG_M]].dropna().to_numpy()
    center = pts.mean(axis=0)
    try:
        hull = pts[ConvexHull(pts).vertices]
    except QhullError:
        continue  # fewer than three points, or all on one line: no envelope to draw
    hull = center + (hull - center) * HULL_PAD
    ax.fill(hull[:, 0], hull[:, 1], facecolor=palette[family], alpha=0.16, edgecolor="none", zorder=1)
    ax.fill(hull[:, 0], hull[:, 1], facecolor="none", edgecolor=palette[family], linewidth=0.9, alpha=0.7, zorder=2)

sns.scatterplot(
    data=df,
    x=LOG_D,
    y=LOG_M,
    hue=FAMILY,
    hue_order=family_order,
    palette=palette,
    style=FAMILY,
    s=60,
    alpha=0.8,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
    legend=False,
    zorder=3,
)

# Performance index guide lines E/ρ = const, labeled with the index they hold constant
log_d_range = np.linspace(df[LOG_D].min() - 1.0, df[LOG_D].max() + 0.5, 200)
y_lo, y_hi = df[LOG_M].min() - 0.5, df[LOG_M].max() + 0.5
for ratio in GUIDE_RATIOS:
    log_m_line = np.log10(ratio) + log_d_range
    mask = (log_m_line >= y_lo) & (log_m_line <= y_hi)
    if mask.sum() > 10:
        vis_d, vis_m = log_d_range[mask], log_m_line[mask]
        ax.plot(vis_d, vis_m, color=INK_MUTED, linewidth=0.7, linestyle="--", alpha=0.6, zorder=0)
        idx = int(len(vis_d) * 0.1)
        ax.text(
            vis_d[idx],
            vis_m[idx] + 0.08,
            f"E/ρ={ratio:g}",
            fontsize=8,
            color=INK_MUTED,
            fontstyle="italic",
            rotation=30,
            ha="left",
            va="bottom",
            zorder=0,
        )

# Lightweight & stiff: the corner of low density and high modulus
ax.annotate(
    "Lightweight\n& Stiff ↗",
    xy=(np.log10(200), np.log10(80)),
    fontsize=8,
    fontstyle="italic",
    color=INK_SOFT,
    ha="center",
    va="center",
    zorder=4,
    bbox={
        "boxstyle": "round,pad=0.4",
        "facecolor": ELEVATED_BG,
        "alpha": 0.85,
        "edgecolor": INK_SOFT,
        "linewidth": 0.5,
    },
)

# Family labels beside each region, joined to the region by a leader line
for family in family_order:
    pts = df.loc[df[FAMILY] == family, [LOG_D, LOG_M]].dropna().to_numpy()
    center = pts.mean(axis=0)
    dx, dy = label_offsets.get(family, (0.5, 0.5))
    ax.annotate(
        family,
        xy=center,
        xytext=(center[0] + dx, center[1] + dy),
        fontsize=8,
        fontweight="bold",
        color=palette[family],
        ha="center",
        va="center",
        zorder=5,
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": ELEVATED_BG,
            "alpha": 0.95,
            "edgecolor": palette[family],
            "linewidth": 0.6,
        },
        arrowprops={"arrowstyle": "-", "color": palette[family], "alpha": 0.7, "linewidth": 0.8},
    )

# Decade tick labels showing real values on the log10 axes
density_ticks = [10, 100, 1000, 10000]
modulus_ticks = [0.001, 0.01, 0.1, 1, 10, 100]
ax.set_xticks([np.log10(v) for v in density_ticks])
ax.set_xticklabels([f"{v:g}" for v in density_ticks])
ax.set_yticks([np.log10(v) for v in modulus_ticks])
ax.set_yticklabels([f"{v:g}" for v in modulus_ticks])

ax.set_xlabel(DENSITY, fontsize=10, color=INK)
ax.set_ylabel(MODULUS, fontsize=10, color=INK)
ax.set_title("scatter-ashby-material · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)
ax.xaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
