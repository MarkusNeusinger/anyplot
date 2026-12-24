""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-24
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
from scipy.spatial import ConvexHull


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
    "Metals": "right",
    "Ceramics": "upper-left",
    "Composites": "left",
    "Polymers": "right",
    "Elastomers": "right",
    "Foams": "lower-right",
    "Natural Materials": "left",
}
# Extra vertical shift (points) of a family label, so its box sits between two guide lines
LABEL_NUDGE = {"Metals": 16, "Polymers": -24, "Natural Materials": 18}
# Well-known materials named at their points: text offset (points) from the point; a label
# set off beyond its region's outline is tied to the point by a thin leader
LANDMARKS = {"Balsa": (5, 0), "HDPE": (30, -12), "EPS foam": (5, 0), "Butyl rubber": (26, -6)}
# Margin of a family region around its points, as a share of the data's log range on each axis
REGION_MARGIN = 0.035
# Room kept between a family outline and the axes edge, as a factor on the log axes
OUTLINE_MARGIN = 2.2
# Share of ink mixed into a family colour for its label text, so it reads on the label box in both themes
LABEL_INK_SHARE = 0.4

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data — density (kg/m³) vs Young's modulus (GPa) for common engineering materials
# Per family: named grades at their typical rounded handbook values (name, kg/m³, GPa)
families = {
    "Metals": {
        "materials": [
            ("Aluminium 6061", 2700, 70),
            ("Ti-6Al-4V", 4500, 115),
            ("Mild steel", 7800, 200),
            ("Ductile cast iron", 7200, 210),
            ("Copper C110", 8900, 130),
            ("Brass C260", 8500, 120),
            ("Stainless 304", 7900, 193),
            ("Titanium grade 2", 4400, 110),
            ("Aluminium 7075", 2800, 73),
            ("Nodular cast iron", 7100, 195),
            ("Aluminium 2024", 2780, 73),
            ("Aluminium 5083", 2660, 71),
            ("Ti-5553", 4650, 110),
            ("Steel 4140", 7850, 205),
            ("Steel 1045", 7850, 205),
            ("Stainless 316", 8000, 193),
            ("Stainless 17-4PH", 7800, 197),
            ("Tin bronze", 8800, 110),
            ("Nickel 200", 8900, 204),
            ("Inconel 718", 8190, 200),
            ("Monel 400", 8800, 179),
            ("Zinc alloy ZA-27", 5000, 78),
            ("Cobalt-chrome", 8300, 230),
            ("Maraging steel", 8000, 190),
            ("Tool steel D2", 7700, 210),
        ]
    },
    "Polymers": {
        "materials": [
            ("HDPE", 950, 0.8),
            ("Polystyrene", 1050, 2.5),
            ("PMMA", 1200, 3.0),
            ("PET", 1400, 3.5),
            ("Nylon 6", 1140, 2.4),
            ("Polypropylene", 900, 1.3),
            ("PVC", 1300, 2.8),
            ("ABS", 1070, 2.0),
            ("LDPE", 920, 0.3),
            ("Polycarbonate", 1200, 2.4),
            ("PEEK", 1300, 3.6),
            ("POM (acetal)", 1410, 3.0),
            ("Nylon 66", 1140, 2.9),
            ("PBT", 1310, 2.6),
            ("Polysulfone", 1240, 2.5),
            ("PPS", 1350, 3.9),
            ("Epoxy", 1200, 3.0),
            ("Polyester resin", 1200, 3.5),
            ("Phenolic", 1300, 3.5),
            ("PLA", 1250, 3.5),
        ]
    },
    "Ceramics": {
        "materials": [
            ("Alumina 99.5%", 3980, 380),
            ("Silica glass", 2200, 70),
            ("Silicon carbide", 3200, 310),
            ("Zirconia", 5700, 200),
            ("Soda-lime glass", 2500, 90),
            ("Alumina 96%", 3900, 350),
            ("Titania", 4200, 230),
            ("Quartz", 2650, 95),
            ("Silicon nitride", 3200, 300),
            ("Boron carbide", 2500, 450),
            ("Aluminium nitride", 3300, 330),
            ("Magnesia", 3580, 300),
            ("Mullite", 2800, 150),
            ("Sialon", 3200, 290),
            ("Beryllia", 2850, 345),
            ("Porcelain", 2400, 70),
            ("Borosilicate glass", 2230, 63),
            ("Glass-ceramic", 2500, 90),
        ]
    },
    "Composites": {
        "materials": [
            ("CFRP unidirectional", 1600, 140),
            ("GFRP woven", 1900, 45),
            ("High-modulus CFRP", 1500, 180),
            ("GFRP chopped strand", 2000, 30),
            ("CFRP quasi-isotropic", 1550, 70),
            ("S-glass/epoxy", 1800, 50),
            ("Aramid/epoxy", 1450, 120),
            ("Basalt/epoxy", 1700, 60),
            ("Carbon/PEEK", 1600, 135),
            ("Glass/polyester SMC", 1800, 14),
            ("Carbon/epoxy woven", 1550, 60),
            ("E-glass/vinyl ester", 1900, 40),
            ("Boron/epoxy", 2000, 210),
            ("Glass/nylon", 1700, 20),
            ("Flax/epoxy", 1300, 35),
        ]
    },
    "Elastomers": {
        "materials": [
            ("Natural rubber", 920, 0.005),
            ("Butyl rubber", 1100, 0.01),
            ("Polyurethane elastomer", 1200, 0.05),
            ("EPDM", 1000, 0.003),
            ("SBR", 1050, 0.02),
            ("Polyisoprene", 960, 0.008),
            ("Nitrile rubber", 1150, 0.04),
            ("Neoprene", 1250, 0.08),
            ("EVA", 950, 0.03),
            ("Fluoroelastomer", 1800, 0.05),
            ("Thermoplastic elastomer", 1100, 0.03),
            ("Silicone rubber", 1200, 0.005),
        ]
    },
    "Foams": {
        "materials": [
            ("Flexible PU foam", 30, 0.001),
            ("EPS foam", 60, 0.01),
            ("Rigid PU foam", 120, 0.05),
            ("PVC foam", 200, 0.2),
            ("Polyethylene foam", 50, 0.005),
            ("PET foam", 100, 0.03),
            ("PMI foam", 250, 0.25),
            ("Phenolic foam", 150, 0.08),
            ("Polypropylene foam", 40, 0.02),
            ("XPS foam", 35, 0.015),
            ("Latex foam", 80, 0.002),
        ]
    },
    "Natural Materials": {
        "materials": [
            ("Pine", 500, 12),
            ("Oak", 700, 14),
            ("Spruce", 400, 8),
            ("Balsa", 200, 1.0),
            ("Birch", 600, 10),
            ("Bamboo", 750, 18),
            ("Cedar", 350, 5),
            ("Hickory", 800, 15),
            ("Leather", 900, 0.3),
            ("Walnut", 650, 11),
            ("Douglas fir", 530, 13),
            ("Maple", 700, 11),
        ]
    },
}

rows = []
for family, props in families.items():
    for name, d, m in props["materials"]:
        rows.append({MATERIAL: name, FAMILY: family, DENSITY: d, MODULUS: m})

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
family_order = list(df[FAMILY].dropna().unique())
palette = {family: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, family in enumerate(family_order)}
region_alpha = 0.18 if THEME == "light" else 0.30

# Canvas — landscape 3200×1800 px (figsize=(8, 4.5) × dpi=400, no bbox_inches="tight")
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set(xscale="log", yscale="log")

# Family regions: the convex hull of a family's points in log space, rounded by a small margin
# (hull of the points plus a circle around each hull vertex), so each region is one closed
# envelope that follows its points. Coordinates are scaled by the data's log range per axis so
# the margin looks the same in both directions.
log_xy = np.log10(df[[DENSITY, MODULUS]].to_numpy(dtype=float))
log_scale_xy = np.nanmax(log_xy, axis=0) - np.nanmin(log_xy, axis=0)
corner = np.linspace(0, 2 * np.pi, 24, endpoint=False)
circle = REGION_MARGIN * np.column_stack([np.cos(corner), np.sin(corner)])
regions = {}
for family in family_order:
    unit_pts = np.log10(df.loc[df[FAMILY] == family, [DENSITY, MODULUS]].to_numpy(dtype=float)) / log_scale_xy
    unit_pts = unit_pts[~np.isnan(unit_pts).any(axis=1)]
    hull_pts = unit_pts[ConvexHull(unit_pts).vertices]
    padded = (hull_pts[:, None, :] + circle[None, :, :]).reshape(-1, 2)
    outline = padded[ConvexHull(padded).vertices] * log_scale_xy
    regions[family] = 10**outline
    ax.fill(*regions[family].T, facecolor=palette[family], alpha=region_alpha, edgecolor="none", zorder=1)
    ax.plot(*np.vstack([regions[family], regions[family][:1]]).T, color=palette[family], lw=0.9, alpha=0.8, zorder=2)
# Extent of the family outlines (data units)
outline_xy = np.vstack(list(regions.values()))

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
# The guide lines' unit, given once for all of them
ax.text(
    0.99,
    0.02,
    "Dashed lines: constant E/ρ, in GPa/(kg/m³)",
    transform=ax.transAxes,
    fontsize=7,
    fontstyle="italic",
    color=INK_MUTED,
    ha="right",
    va="bottom",
)

# Family labels beside their regions, anchored at the family's outermost point on that side
# per side: density quantile, modulus quantile, offset in points, text alignment
side_layout = {
    "above": (0.5, 1.0, 0, 12, "center", "bottom"),
    "upper-left": (0.0, 1.0, -6, 3, "right", "bottom"),
    "lower-right": (1.0, 0.0, 8, -4, "left", "top"),
    "below": (0.5, 0.0, 0, -12, "center", "top"),
    "left": (0.0, 0.5, -12, 0, "right", "center"),
    "right": (1.0, 0.5, 12, 0, "left", "center"),
}
# Corner sides anchor at a vertex of the outline: the topmost one, or the rightmost of the lower part
corner_anchors = {
    "upper-left": lambda o: o[np.argmax(o[:, 1])],
    "lower-right": lambda o: (lambda low: low[np.argmax(low[:, 0])])(o[o[:, 1] <= np.quantile(o[:, 1], 0.4)]),
}
for family in family_order:
    outline = regions[family]
    q_d, q_m, dx, dy, ha, va = side_layout[LABEL_SIDE.get(family, "above")]
    # the outline's extreme on that side: its top or bottom vertex, or its left or right vertex
    corner_anchor = corner_anchors.get(LABEL_SIDE.get(family))
    if corner_anchor is not None:
        anchor_d, anchor_m = corner_anchor(outline)
    elif q_m in (0.0, 1.0):
        anchor_d, anchor_m = outline[np.argmax(outline[:, 1] if q_m else -outline[:, 1])]
    else:
        anchor_d, anchor_m = outline[np.argmax(outline[:, 0] if q_d else -outline[:, 0])]
    text_rgb = np.average(
        sns.color_palette([palette[family], INK]), axis=0, weights=[1 - LABEL_INK_SHARE, LABEL_INK_SHARE]
    )
    ax.annotate(
        family,
        xy=(anchor_d, anchor_m),
        xytext=(dx, dy + LABEL_NUDGE.get(family, 0)),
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

# Landmark materials: small, subordinate text right beside the point, with a page-coloured halo
for name, (dx, dy) in LANDMARKS.items():
    match = df[df[MATERIAL] == name]
    if match.empty:
        continue
    point = match.iloc[0]
    ax.annotate(
        name,
        xy=(point[DENSITY], point[MODULUS]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=7,
        color=INK_SOFT,
        ha="left",
        va="center",
        arrowprops={"arrowstyle": "-", "color": INK_SOFT, "lw": 0.5, "shrinkA": 1, "shrinkB": 3},
        path_effects=[pe.withStroke(linewidth=2, foreground=PAGE_BG)],
        zorder=4,
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
