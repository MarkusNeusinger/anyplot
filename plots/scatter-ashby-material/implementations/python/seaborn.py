""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-06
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

# Per family: the density and modulus span of its grades, reference grades with handbook
# values (name, kg/m³, GPa), and further named grades whose values are sampled in that span
families = {
    "Metals": {
        "density": (2700, 8900),
        "modulus": (45, 400),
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
        ],
        "sampled": [
            "Aluminium 2024",
            "Aluminium 5083",
            "Ti-5553",
            "Steel 4140",
            "Steel 1045",
            "Stainless 316",
            "Stainless 17-4PH",
            "Tin bronze",
            "Nickel 200",
            "Inconel 718",
            "Monel 400",
            "Zinc alloy ZA-27",
            "Cobalt-chrome",
            "Maraging steel",
            "Tool steel D2",
        ],
    },
    "Polymers": {
        "density": (900, 1500),
        "modulus": (0.2, 4.0),
        "materials": [
            ("HDPE", 950, 0.8),
            ("Polystyrene", 1050, 2.5),
            ("PMMA", 1200, 3.0),
            ("PET", 1400, 3.5),
            ("Nylon 6", 1140, 2.4),
            ("Polypropylene", 900, 1.3),
            ("PVC", 1300, 2.8),
            ("ABS", 1070, 2.0),
        ],
        "sampled": [
            "LDPE",
            "Polycarbonate",
            "PEEK",
            "POM (acetal)",
            "Nylon 66",
            "PBT",
            "Polysulfone",
            "PPS",
            "Epoxy",
            "Polyester resin",
            "Phenolic",
            "PLA",
        ],
    },
    "Ceramics": {
        "density": (2200, 6000),
        "modulus": (70, 450),
        "materials": [
            ("Alumina 99.5%", 3980, 380),
            ("Silica glass", 2200, 70),
            ("Silicon carbide", 3200, 310),
            ("Zirconia", 5700, 200),
            ("Soda-lime glass", 2500, 90),
            ("Alumina 96%", 3900, 350),
            ("Titania", 5000, 170),
            ("Quartz", 2650, 95),
        ],
        "sampled": [
            "Silicon nitride",
            "Boron carbide",
            "Aluminium nitride",
            "Magnesia",
            "Mullite",
            "Sialon",
            "Beryllia",
            "Porcelain",
            "Borosilicate glass",
            "Glass-ceramic",
        ],
    },
    "Composites": {
        "density": (1400, 2200),
        "modulus": (15, 200),
        "materials": [
            ("CFRP unidirectional", 1600, 140),
            ("GFRP woven", 1900, 45),
            ("High-modulus CFRP", 1500, 180),
            ("GFRP chopped strand", 2000, 30),
            ("CFRP quasi-isotropic", 1550, 70),
            ("S-glass/epoxy", 1800, 50),
            ("Aramid/epoxy", 1450, 120),
            ("Basalt/epoxy", 1700, 60),
        ],
        "sampled": [
            "Carbon/PEEK",
            "Glass/polyester SMC",
            "Carbon/epoxy woven",
            "E-glass/vinyl ester",
            "Boron/epoxy",
            "Glass/nylon",
            "Flax/epoxy",
        ],
    },
    "Elastomers": {
        "density": (900, 1300),
        "modulus": (0.002, 0.1),
        "materials": [
            ("Natural rubber", 920, 0.005),
            ("Butyl rubber", 1100, 0.01),
            ("Polyurethane elastomer", 1200, 0.05),
            ("EPDM", 1000, 0.003),
            ("SBR", 1050, 0.02),
            ("Polyisoprene", 960, 0.008),
            ("Nitrile rubber", 1150, 0.04),
            ("Neoprene", 1250, 0.08),
        ],
        "sampled": ["EVA", "Fluoroelastomer", "Thermoplastic elastomer", "Silicone rubber"],
    },
    "Foams": {
        "density": (25, 300),
        "modulus": (0.001, 0.3),
        "materials": [
            ("Flexible PU foam", 30, 0.001),
            ("EPS foam", 60, 0.01),
            ("Rigid PU foam", 120, 0.05),
            ("PVC foam", 200, 0.2),
            ("Polyethylene foam", 50, 0.005),
            ("PET foam", 100, 0.03),
            ("PMI foam", 250, 0.25),
            ("Phenolic foam", 150, 0.08),
        ],
        "sampled": ["Melamine foam", "Polypropylene foam", "Silicone foam", "Polyimide foam", "XPS foam", "Latex foam"],
    },
    "Natural Materials": {
        "density": (150, 1300),
        "modulus": (0.1, 20),
        "materials": [
            ("Pine", 500, 12),
            ("Oak", 700, 14),
            ("Spruce", 400, 8),
            ("Balsa", 200, 1.0),
            ("Birch", 600, 10),
            ("Bamboo", 1200, 18),
            ("Cedar", 350, 5),
            ("Hickory", 800, 15),
        ],
        "sampled": ["Leather", "Walnut", "Douglas fir", "Maple"],
    },
}

rows = []
for family, props in families.items():
    points = list(props["materials"])
    sampled_n = len(props["sampled"])
    if sampled_n > 0:
        log_d_min, log_d_max = np.log10(props["density"][0]), np.log10(props["density"][1])
        log_m_min, log_m_max = np.log10(props["modulus"][0]), np.log10(props["modulus"][1])
        sampled_d = 10 ** np.random.uniform(log_d_min, log_d_max, sampled_n)
        sampled_m = 10 ** np.random.uniform(log_m_min, log_m_max, sampled_n)
        points += zip(props["sampled"], sampled_d, sampled_m, strict=True)
    for name, d, m in points:
        rows.append({MATERIAL: name, FAMILY: family, DENSITY: d, MODULUS: m})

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
