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


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, one position per material family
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

# Constants
PERFORMANCE_INDICES = [0.01, 1.0]  # guide lines of constant E/rho (GPa per kg/m³)

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)

families = {
    "Metals": {
        "density": (2700, 8900),
        "modulus": (45, 400),
        "n": 25,
        "materials": [
            (2700, 70),
            (4500, 115),
            (7800, 200),
            (7200, 210),
            (8900, 130),
            (8500, 120),
            (7900, 193),
            (4400, 110),
            (2800, 73),
            (7100, 195),
        ],
    },
    "Polymers": {
        "density": (900, 1500),
        "modulus": (0.2, 4.0),
        "n": 20,
        "materials": [
            (950, 0.8),
            (1050, 2.5),
            (1200, 3.0),
            (1400, 3.5),
            (1140, 2.4),
            (900, 1.3),
            (1300, 2.8),
            (1070, 2.0),
        ],
    },
    "Ceramics": {
        "density": (2200, 6000),
        "modulus": (70, 450),
        "n": 18,
        "materials": [
            (3980, 380),
            (2200, 70),
            (3200, 310),
            (5700, 200),
            (2500, 90),
            (3900, 350),
            (5000, 170),
            (2650, 95),
        ],
    },
    "Composites": {
        "density": (1400, 2200),
        "modulus": (15, 200),
        "n": 15,
        "materials": [
            (1600, 140),
            (1900, 45),
            (1500, 180),
            (2000, 30),
            (1550, 70),
            (1800, 50),
            (1450, 120),
            (1700, 60),
        ],
    },
    "Elastomers": {
        "density": (900, 1300),
        "modulus": (0.002, 0.1),
        "n": 12,
        "materials": [
            (920, 0.005),
            (1100, 0.01),
            (1200, 0.05),
            (1000, 0.003),
            (1050, 0.02),
            (960, 0.008),
            (1150, 0.04),
            (1250, 0.08),
        ],
    },
    "Foams": {
        "density": (25, 300),
        "modulus": (0.001, 0.3),
        "n": 14,
        "materials": [
            (30, 0.001),
            (60, 0.01),
            (120, 0.05),
            (200, 0.2),
            (50, 0.005),
            (100, 0.03),
            (250, 0.25),
            (150, 0.08),
        ],
    },
    "Natural Materials": {
        "density": (150, 1300),
        "modulus": (0.1, 20),
        "n": 12,
        "materials": [(500, 12), (700, 14), (400, 8), (200, 1.0), (600, 10), (1200, 18), (350, 5), (800, 15)],
    },
}

rows = []
for family, props in families.items():
    for d, m in props["materials"]:
        rows.append((family, d, m))
    extra_n = props["n"] - len(props["materials"])
    if extra_n > 0:
        log_d_min, log_d_max = np.log10(props["density"][0]), np.log10(props["density"][1])
        log_m_min, log_m_max = np.log10(props["modulus"][0]), np.log10(props["modulus"][1])
        extra_d = 10 ** np.random.uniform(log_d_min, log_d_max, extra_n)
        extra_m = 10 ** np.random.uniform(log_m_min, log_m_max, extra_n)
        for d, m in zip(extra_d, extra_m, strict=True):
            rows.append((family, d, m))

df = pd.DataFrame(rows, columns=[FAMILY, DENSITY, MODULUS])
df[MATERIAL] = df[FAMILY] + " " + (df.groupby(FAMILY, sort=False).cumcount() + 1).astype(str)

# Plot
family_order = list(df[FAMILY].dropna().unique())
palette = {family: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, family in enumerate(family_order)}

# Both properties span decades: draw in log10 space and label the ticks with the real values
log_d = np.log10(df[DENSITY])
log_m = np.log10(df[MODULUS])

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400, no bbox_inches="tight")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# KDE envelopes — seaborn's idiomatic family-region feature
sns.kdeplot(
    x=log_d,
    y=log_m,
    hue=df[FAMILY],
    hue_order=family_order,
    palette=palette,
    levels=2,
    thresh=0.3,
    fill=True,
    alpha=0.12,
    linewidths=0,
    ax=ax,
    legend=False,
    zorder=1,
    common_norm=False,
)

# Scatter points
sns.scatterplot(
    x=log_d,
    y=log_m,
    hue=df[FAMILY],
    hue_order=family_order,
    palette=palette,
    style=df[FAMILY],
    s=80,
    alpha=0.75,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
    legend=False,
    zorder=3,
)

# Performance index guide lines E/rho = const, clipped to the span of the data
guide_d = np.linspace(log_d.min() - 0.3, log_d.max() + 0.3, 200)
for ratio in PERFORMANCE_INDICES:
    guide_m = np.log10(ratio) + guide_d
    inside = (guide_m >= log_m.min() - 0.3) & (guide_m <= log_m.max() + 0.3)
    ax.plot(guide_d[inside], guide_m[inside], color=INK_MUTED, linewidth=0.7, linestyle="--", alpha=0.5, zorder=0)
    if not inside.any():
        continue
    idx = int(inside.sum() * 0.12)
    ax.text(
        guide_d[inside][idx],
        guide_m[inside][idx] + 0.1,
        f"E/ρ={ratio:g}",
        fontsize=8,
        color=INK_MUTED,
        fontstyle="italic",
        rotation=30,
        ha="center",
        va="bottom",
        zorder=0,
    )

# Lightweight & stiff: the corner of the chart that guide-line slopes point to
ax.annotate(
    "Lightweight\n& Stiff ↗",
    xy=(0.1, 0.9),
    xycoords="axes fraction",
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

# Family labels: pushed sideways away from the middle of all family centroids, up or down by height
centroids = pd.DataFrame({"x": log_d, "y": log_m, "family": df[FAMILY]}).groupby("family", sort=False).mean()
middle = centroids.mean()
low_third = centroids["y"].quantile(0.3)  # only the lowest families get their label below
for family in family_order:
    cx, cy = centroids.loc[family]
    direction = np.array(
        [np.sign(cx - middle["x"]) * 0.8 + (cx - middle["x"]) * 1.5, np.clip((cy - low_third) * 0.8, -1, 1)]
    )
    direction = direction / max(np.hypot(*direction), 1e-9)
    color = palette[family]
    ax.annotate(
        family,
        xy=(cx, cy),
        xytext=tuple(direction * 48),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=color,
        ha="center",
        va="center",
        zorder=5,
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": ELEVATED_BG,
            "alpha": 0.9,
            "edgecolor": color,
            "linewidth": 0.5,
        },
        arrowprops={"arrowstyle": "-", "color": color, "alpha": 0.5, "linewidth": 0.8},
    )

# Tick labels showing real values on the log10 axes: one tick per decade of the data
density_ticks = 10.0 ** np.arange(np.floor(log_d.min()), np.ceil(log_d.max()) + 1)
modulus_ticks = 10.0 ** np.arange(np.floor(log_m.min()), np.floor(log_m.max()) + 1)
ax.set_xticks(np.log10(density_ticks))
ax.set_xticklabels([f"{v:g}" for v in density_ticks])
ax.set_yticks(np.log10(modulus_ticks))
ax.set_yticklabels([f"{v:g}" for v in modulus_ticks])

ax.set_xlabel(DENSITY, fontsize=10, color=INK)
ax.set_ylabel(MODULUS, fontsize=10, color=INK)
ax.set_title("scatter-ashby-material · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)

ax.set_ylim(log_m.min() - 0.5, log_m.max() + 1.0)  # headroom for the family labels above the dense corner

sns.despine(ax=ax)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
