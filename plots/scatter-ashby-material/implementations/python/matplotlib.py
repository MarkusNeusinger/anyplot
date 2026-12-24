"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
MATERIAL = "Material"  # role: material
FAMILY = "Family"  # role: family
DENSITY = "Density (kg/m$^3$)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Typical handbook values: (material, density in kg/m^3, Young's modulus in GPa, named on the plot)
materials = {
    "Metals": [
        ("Steel", 7850, 210, False),
        ("Cast iron", 7100, 100, False),
        ("Stainless steel", 8000, 193, False),
        ("Aluminium", 2700, 70, True),
        ("Titanium", 4500, 116, False),
        ("Copper", 8960, 120, False),
        ("Brass", 8500, 100, False),
        ("Nickel", 8900, 200, False),
        ("Magnesium", 1740, 45, False),
        ("Zinc", 7140, 90, False),
        ("Lead", 11340, 16, True),
        ("Bronze", 8800, 110, False),
        ("Tin", 7300, 50, False),
        ("Molybdenum", 10200, 330, False),
    ],
    "Polymers": [
        ("LDPE", 920, 0.3, True),
        ("HDPE", 950, 0.9, False),
        ("Polypropylene", 900, 1.5, False),
        ("Polystyrene", 1050, 3.0, False),
        ("PVC", 1400, 3.0, False),
        ("PMMA", 1180, 3.0, False),
        ("PET", 1380, 2.8, False),
        ("Nylon 66", 1140, 2.9, False),
        ("Polycarbonate", 1200, 2.4, False),
        ("ABS", 1050, 2.3, False),
        ("Epoxy", 1200, 3.0, False),
        ("PEEK", 1300, 3.8, False),
        ("Acetal (POM)", 1410, 3.0, False),
    ],
    "Ceramics": [
        ("Alumina", 3900, 370, True),
        ("Silicon carbide", 3200, 410, False),
        ("Silicon nitride", 3200, 300, False),
        ("Zirconia", 5700, 205, False),
        ("Soda-lime glass", 2500, 70, False),
        ("Concrete", 2400, 30, False),
        ("Brick", 2000, 20, False),
        ("Porcelain", 2400, 65, False),
        ("Boron carbide", 2500, 450, False),
        ("Magnesia", 3580, 300, False),
        ("Fused silica", 2200, 72, False),
        ("Granite", 2650, 60, False),
    ],
    "Composites": [
        ("CFRP, unidirectional", 1600, 130, True),
        ("CFRP, quasi-isotropic", 1550, 50, False),
        ("GFRP, woven", 1850, 25, False),
        ("GFRP, unidirectional", 2000, 45, False),
        ("Aramid-epoxy", 1350, 55, False),
        ("Boron-epoxy", 2000, 210, False),
        ("Polyester SMC", 1800, 15, False),
        ("Al-SiC composite", 2900, 100, False),
    ],
    "Elastomers": [
        ("Natural rubber", 920, 0.002, True),
        ("Silicone rubber", 1150, 0.005, False),
        ("Neoprene", 1230, 0.002, False),
        ("Butyl rubber", 920, 0.001, False),
        ("EPDM", 860, 0.004, False),
        ("Nitrile rubber", 1000, 0.005, False),
        ("Polyurethane elastomer", 1200, 0.02, False),
        ("SBR", 940, 0.003, False),
    ],
    "Foams": [
        ("Flexible PU foam", 50, 0.001, False),
        ("EPS foam", 30, 0.006, False),
        ("XPS foam", 35, 0.02, False),
        ("Rigid PU foam", 60, 0.04, False),
        ("PE foam", 35, 0.003, False),
        ("Phenolic foam", 50, 0.03, False),
        ("PVC foam", 100, 0.08, False),
        ("PET foam", 100, 0.05, False),
        ("Aluminium foam", 300, 1.0, False),
        ("Glass foam", 150, 0.2, False),
    ],
    "Natural Materials": [
        ("Balsa", 160, 3.0, True),
        ("Cork", 180, 0.03, True),
        ("Pine", 500, 9, False),
        ("Spruce", 450, 10, False),
        ("Oak", 700, 12, False),
        ("Beech", 720, 14, False),
        ("Bamboo", 700, 17, False),
        ("Plywood", 600, 8, False),
        ("Walnut", 650, 11, False),
        ("Cortical bone", 1900, 18, False),
    ],
}

df = pd.DataFrame(
    [
        {MATERIAL: name, FAMILY: family, DENSITY: rho, MODULUS: e, LANDMARK: named}
        for family, rows in materials.items()
        for name, rho, e, named in rows
    ]
)

# Plot
# Label offsets in points: family labels from their envelope's centre (dx, dy, ha, va), landmark names from their point
FAMILY_LABEL = {
    "Metals": (9500, 650, "center", "bottom"),
    "Polymers": (1550, 0.8, "left", "center"),
    "Ceramics": (3500, 700, "center", "bottom"),
    "Composites": (1150, 50, "right", "center"),
    "Elastomers": (1050, 0.04, "center", "bottom"),
    "Foams": (60, 0.3, "center", "bottom"),
    "Natural Materials": (200, 9, "center", "bottom"),
}
LANDMARK_LABEL = {
    "Aluminium": (14, -40, "left", "center"),
    "CFRP, unidirectional": (-5, 9, "right", "bottom"),
    "Natural rubber": (-5, 0, "right", "center"),
    "Balsa": (-5, 6, "right", "bottom"),
}
# (E/rho in GPa.m3/Mg, label, density where the label sits)
GUIDES = [(0.01, r"$E/\rho = 10$ kPa$\cdot$m$^3$/kg", 3000), (1.0, r"$E/\rho = 1$ GPa$\cdot$m$^3$/Mg", 6200)]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

x_lo, x_hi = df[DENSITY].min() / 2, df[DENSITY].max() * 2.5
y_lo, y_hi = df[MODULUS].min() / 2, df[MODULUS].max() * 3

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(x_lo, x_hi)
ax.set_ylim(y_lo, y_hi)
ax.set_xlabel(DENSITY, fontsize=10, color=INK, labelpad=6)
ax.set_ylabel(MODULUS, fontsize=10, color=INK, labelpad=6)
ax.set_title(
    "scatter-ashby-material · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)

for spine in ax.spines.values():
    spine.set_visible(False)

ax.grid(True, which="major", alpha=0.15, linewidth=0.6, color=INK, zorder=0)
ax.grid(True, which="minor", alpha=0.08, linewidth=0.4, color=INK, zorder=0)
fig.tight_layout()

# Axes size in inches per decade, so envelope margins are even on screen
box = ax.get_position()
in_per_x_decade = fig.get_figwidth() * box.width / np.log10(x_hi / x_lo)
in_per_y_decade = fig.get_figheight() * box.height / np.log10(y_hi / y_lo)
MARGIN_IN = 0.1
margin = np.array([MARGIN_IN / in_per_x_decade, MARGIN_IN / in_per_y_decade])
ring = np.linspace(0, 2 * np.pi, 48, endpoint=False)
ring = np.column_stack([np.cos(ring), np.sin(ring)]) * margin

for i, (family_name, rows) in enumerate(df.dropna(subset=[DENSITY, MODULUS]).groupby(FAMILY, sort=False)):
    density = rows[DENSITY].to_numpy(dtype=float)
    modulus = rows[MODULUS].to_numpy(dtype=float)
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]

    ax.scatter(density, modulus, s=26, alpha=0.85, color=color, edgecolors=PAGE_BG, linewidth=0.4, zorder=4)

    # Envelope: convex hull of every point grown by the same margin on screen
    log_pts = np.column_stack([np.log10(density), np.log10(modulus)])
    grown = (log_pts[:, None, :] + ring[None, :, :]).reshape(-1, 2)
    hull_verts = grown[ConvexHull(grown).vertices]
    outline = 10**hull_verts
    ax.add_patch(mpatches.Polygon(outline, facecolor=color, edgecolor="none", alpha=0.15, zorder=2))
    ax.add_patch(mpatches.Polygon(outline, facecolor="none", edgecolor=color, alpha=0.6, linewidth=1.2, zorder=3))

    # Hand-placed label where the table is the sample's; otherwise centred above the envelope
    auto_label = (10 ** log_pts[:, 0].mean(), 10 ** (hull_verts[:, 1].max() + 0.05), "center", "bottom")
    lx, ly, ha, va = FAMILY_LABEL.get(family_name, auto_label)
    ax.text(
        lx,
        ly,
        family_name,
        fontsize=9,
        fontweight="bold",
        color=color,
        ha=ha,
        va=va,
        zorder=6,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
    )

# Names of the landmark materials, at their points
for _, row in df[df[LANDMARK]].iterrows():
    dx, dy, ha, va = LANDMARK_LABEL.get(row[MATERIAL], (5, 0, "left", "center"))
    ax.annotate(
        row[MATERIAL],
        xy=(row[DENSITY], row[MODULUS]),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=8,
        color=INK,
        ha=ha,
        va=va,
        zorder=6,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.5} if np.hypot(dx, dy) > 12 else None,
    )

# Guide lines for constant E/rho (lightweight stiffness index), labeled along their own slope
guide_density = np.logspace(np.log10(x_lo), np.log10(x_hi), 100)
guide_angle = np.degrees(np.arctan2(in_per_y_decade, in_per_x_decade))
for c_val, label_text, label_x in GUIDES:
    guide_modulus = c_val * guide_density / 1000
    mask = (guide_modulus >= y_lo) & (guide_modulus <= y_hi)
    ax.plot(
        guide_density[mask], guide_modulus[mask], color=INK_MUTED, linewidth=0.8, linestyle="--", alpha=0.6, zorder=1
    )
    if not mask.any():
        continue
    ax.text(
        label_x,
        c_val * label_x / 1000,
        label_text,
        fontsize=8,
        color=INK_MUTED,
        rotation=guide_angle,
        rotation_mode="anchor",
        ha="center",
        va="top",
    )

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
