""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import sys


# Remove the script's own directory from sys.path so that matplotlib.py (a sibling
# implementation file) does not shadow the installed matplotlib package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import matplotlib.patheffects as pe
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
# Performance index E/ρ (GPa per kg/m³) held constant along each guide line
GUIDE_RATIOS = [0.001, 0.01, 0.1]
# Side of its region on which each classic Ashby family is labelled; other families go above
LABEL_SIDE = {
    "Metals": "below",
    "Ceramics": "above",
    "Composites": "left",
    "Polymers": "right",
    "Elastomers": "right",
    "Foams": "right",
    "Natural Materials": "left",
}
# Room kept between a family outline and the axes edge, as a factor on the log axes
OUTLINE_MARGIN = 1.4
# Share of ink mixed into a family colour for its label text, so it reads on the label box in both themes
LABEL_INK_SHARE = 0.4

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data — density (kg/m³) vs Young's modulus (GPa) for common engineering materials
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
    points = list(props["materials"])
    extra_n = props["n"] - len(props["materials"])
    if extra_n > 0:
        log_d_min, log_d_max = np.log10(props["density"][0]), np.log10(props["density"][1])
        log_m_min, log_m_max = np.log10(props["modulus"][0]), np.log10(props["modulus"][1])
        extra_d = 10 ** np.random.uniform(log_d_min, log_d_max, extra_n)
        extra_m = 10 ** np.random.uniform(log_m_min, log_m_max, extra_n)
        points += zip(extra_d, extra_m, strict=True)
    # each point is named after its family and its number within it
    for k, (d, m) in enumerate(points, start=1):
        rows.append({MATERIAL: f"{family} {k}", FAMILY: family, DENSITY: d, MODULUS: m})

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
family_order = list(df[FAMILY].dropna().unique())
palette = {family: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, family in enumerate(family_order)}
region_alpha = 0.18 if THEME == "light" else 0.30

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400, no bbox_inches="tight")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Family regions: a filled bivariate KDE per family, estimated in log space, cut low
# enough (thresh) to enclose every point and smoothed (bw_adjust) just wide enough that
# each family stays one closed region instead of a ring of islands around its points
kde_args = {
    "data": df,
    "x": DENSITY,
    "y": MODULUS,
    "hue": FAMILY,
    "hue_order": family_order,
    "palette": palette,
    "log_scale": True,
    "common_norm": False,
    "bw_adjust": 0.8,
    "thresh": 0.03,
    "legend": False,
    "ax": ax,
}
sns.kdeplot(**kde_args, levels=2, fill=True, alpha=region_alpha, zorder=1)
sns.kdeplot(**kde_args, levels=1, linewidths=0.9, alpha=0.8, zorder=2)
# Extent of the family outlines (data units), read before the scatter adds its marker paths;
# empty when no family has enough points for a density estimate
outline_xy = np.vstack([np.empty((0, 2))] + [path.vertices for region in ax.collections for path in region.get_paths()])

# Material points, family encoded by color and marker shape
sns.scatterplot(
    data=df,
    x=DENSITY,
    y=MODULUS,
    hue=FAMILY,
    hue_order=family_order,
    palette=palette,
    style=FAMILY,
    s=60,
    alpha=0.85,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
    legend=False,
    zorder=3,
)

# Axis limits: half a decade beyond the data on each side, widened where a family
# outline reaches further, so every region closes inside the axes
x_lo = min(df[DENSITY].min() / 3, outline_xy[:, 0].min(initial=np.inf) / OUTLINE_MARGIN)
x_hi = max(df[DENSITY].max() * 3, outline_xy[:, 0].max(initial=0) * OUTLINE_MARGIN)
y_lo = min(df[MODULUS].min() / 3, outline_xy[:, 1].min(initial=np.inf) / OUTLINE_MARGIN)
y_hi = max(df[MODULUS].max() * 3, outline_xy[:, 1].max(initial=0) * OUTLINE_MARGIN)
ax.set(xlim=(x_lo, x_hi), ylim=(y_lo, y_hi))

ax.set_xlabel(DENSITY, fontsize=10, color=INK)
ax.set_ylabel(MODULUS, fontsize=10, color=INK)
# The title pad leaves room for a family label set above the topmost region
ax.set_title(
    "scatter-ashby-material · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.grid(True, which="major", alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax)

# Fill the canvas; the in-axes labels below are placed after the layout is final
plt.tight_layout()

# On-screen angle of a unit-slope line, so the guide labels follow their lines
(px0, py0), (px1, py1) = ax.transData.transform([(x_lo, y_lo), (x_lo * 10, y_lo * 10)])
guide_angle = np.degrees(np.arctan2(py1 - py0, px1 - px0))

# Guide lines of constant E/ρ: straight and parallel on log-log axes
for ratio in GUIDE_RATIOS:
    d_start, d_end = max(x_lo, y_lo / ratio), min(x_hi, y_hi / ratio)
    if d_start >= d_end:
        continue
    ax.plot([d_start, d_end], [ratio * d_start, ratio * d_end], color=INK_MUTED, lw=0.8, ls="--", alpha=0.6, zorder=0)
    label_d = d_start * (d_end / d_start) ** 0.15
    ax.annotate(
        f"E/ρ = {ratio:g}",
        xy=(label_d, ratio * label_d),
        xytext=(-4, 4),
        textcoords="offset points",
        fontsize=8,
        fontstyle="italic",
        color=INK_MUTED,
        rotation=guide_angle,
        rotation_mode="anchor",
        ha="right",
        va="bottom",
        # above the region outlines, with a page-coloured halo, so an outline never runs through the text
        path_effects=[pe.withStroke(linewidth=1.8, foreground=PAGE_BG)],
        zorder=2.5,
    )

# Family labels beside their regions, anchored at the family's outermost point on that side
# per side: density quantile, modulus quantile, offset in points, text alignment
side_layout = {
    "above": (0.5, 1.0, 0, 12, "center", "bottom"),
    "below": (0.5, 0.0, 0, -12, "center", "top"),
    "left": (0.0, 0.5, -12, 0, "right", "center"),
    "right": (1.0, 0.5, 12, 0, "left", "center"),
}
for family in family_order:
    subset = df[df[FAMILY] == family]
    q_d, q_m, dx, dy, ha, va = side_layout[LABEL_SIDE.get(family, "above")]
    anchor_d, anchor_m = subset[DENSITY].quantile(q_d), subset[MODULUS].quantile(q_m)
    text_rgb = np.average(
        sns.color_palette([palette[family], INK]), axis=0, weights=[1 - LABEL_INK_SHARE, LABEL_INK_SHARE]
    )
    ax.annotate(
        family,
        xy=(anchor_d, anchor_m),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=text_rgb,
        ha=ha,
        va=va,
        zorder=5,
        bbox={
            "boxstyle": "round,pad=0.3",
            "facecolor": ELEVATED_BG,
            "alpha": 0.9,
            "edgecolor": palette[family],
            "lw": 0.6,
        },
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
