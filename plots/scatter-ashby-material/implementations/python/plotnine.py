"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_abline,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_log10,
    scale_y_log10,
    theme,
    theme_minimal,
)
from scipy.spatial import ConvexHull


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — all eight positions, one per material family in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Margin of each family region around its outermost points, in decades (x, y); the two
# differ so the rim is about the same distance from the points on screen in both directions.
REGION_MARGIN = (0.07, 0.17)
# Family label anchor (density, modulus): beside each region, clear of its points and neighbours
LABEL_AT = {
    "Metals": (13000, 1000),
    "Ceramics": (3500, 1000),
    "Polymers": (4800, 1.6),
    "Composites": (850, 300),
    "Elastomers": (3300, 0.005),
    "Foams": (33, 0.4),
    "Natural": (300, 40),
}
# Landmark names: offset from the point in decades (x, y) ; a positive x offset puts the text right of the point, otherwise left of it
LANDMARK_NUDGES = {
    "Steel": (0.05, -0.17),
    "Titanium": (0.05, -0.2),
    "Aluminum": (0.09, -0.3),
    "Alumina": (0.05, 0.1),
    "CFRP": (-0.05, 0.0),
    "HDPE": (0.04, -0.2),
    "PMMA": (0.02, 0.3),
    "Natural rubber": (0.04, 0.0),
    "Balsa": (-0.04, 0.2),
    "Cork": (0.04, -0.2),
    "EPS foam": (-0.04, 0.0),
}
# E/ρ guide lines: index values (GPa·m³/kg) and the density where each label starts
GUIDE_INDEX = [0.001, 0.01, 0.1]
GUIDE_LABEL_X = 11.0

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data — typical handbook values: density (kg/m³) and Young's modulus (GPa) of real materials
materials = [
    ("Steel", "Metals", 7850, 210, True),
    ("Stainless steel", "Metals", 8000, 193, False),
    ("Cast iron", "Metals", 7200, 110, False),
    ("Nickel", "Metals", 8900, 200, False),
    ("Copper", "Metals", 8960, 120, False),
    ("Brass", "Metals", 8500, 100, False),
    ("Zinc", "Metals", 7140, 105, False),
    ("Tin", "Metals", 7300, 50, False),
    ("Lead", "Metals", 11340, 16, False),
    ("Silver", "Metals", 10490, 83, False),
    ("Gold", "Metals", 19300, 79, False),
    ("Molybdenum", "Metals", 10200, 330, False),
    ("Tungsten", "Metals", 19250, 411, False),
    ("Titanium", "Metals", 4500, 116, True),
    ("Aluminum", "Metals", 2700, 70, True),
    ("Magnesium", "Metals", 1740, 45, False),
    ("Alumina", "Ceramics", 3900, 370, True),
    ("Silicon carbide", "Ceramics", 3200, 410, False),
    ("Silicon nitride", "Ceramics", 3200, 300, False),
    ("Zirconia", "Ceramics", 6000, 205, False),
    ("Boron carbide", "Ceramics", 2520, 450, False),
    ("Soda-lime glass", "Ceramics", 2500, 70, False),
    ("Porcelain", "Ceramics", 2400, 70, False),
    ("Granite", "Ceramics", 2650, 60, False),
    ("Concrete", "Ceramics", 2400, 40, False),
    ("HDPE", "Polymers", 950, 1.0, True),
    ("LDPE", "Polymers", 920, 0.3, False),
    ("Polypropylene", "Polymers", 900, 1.5, False),
    ("PVC", "Polymers", 1400, 3.0, False),
    ("Polystyrene", "Polymers", 1050, 3.2, False),
    ("PMMA", "Polymers", 1190, 3.1, True),
    ("Nylon 6,6", "Polymers", 1140, 2.9, False),
    ("PET", "Polymers", 1380, 2.8, False),
    ("Polycarbonate", "Polymers", 1200, 2.4, False),
    ("PTFE", "Polymers", 2170, 0.5, False),
    ("PEEK", "Polymers", 1300, 3.9, False),
    ("Epoxy", "Polymers", 1200, 3.0, False),
    ("CFRP", "Composites", 1550, 70, True),
    ("CFRP, unidirectional", "Composites", 1600, 135, False),
    ("GFRP", "Composites", 1900, 25, False),
    ("Glass-epoxy", "Composites", 1850, 20, False),
    ("Aramid-epoxy", "Composites", 1350, 40, False),
    ("Boron-epoxy", "Composites", 2000, 200, False),
    ("Sheet molding compound", "Composites", 1800, 15, False),
    ("Natural rubber", "Elastomers", 920, 0.002, True),
    ("Silicone rubber", "Elastomers", 1100, 0.005, False),
    ("Neoprene", "Elastomers", 1250, 0.0016, False),
    ("Butyl rubber", "Elastomers", 920, 0.001, False),
    ("EPDM", "Elastomers", 860, 0.0008, False),
    ("Nitrile rubber", "Elastomers", 1000, 0.004, False),
    ("Polyurethane elastomer", "Elastomers", 1200, 0.02, False),
    ("EPS foam", "Foams", 25, 0.0035, True),
    ("XPS foam", "Foams", 35, 0.012, False),
    ("Flexible PU foam", "Foams", 40, 0.0005, False),
    ("Polyethylene foam", "Foams", 35, 0.0008, False),
    ("Rigid PU foam", "Foams", 60, 0.04, False),
    ("Phenolic foam", "Foams", 50, 0.02, False),
    ("PVC foam", "Foams", 100, 0.07, False),
    ("PMI foam", "Foams", 110, 0.18, False),
    ("Aluminum foam", "Foams", 300, 0.6, False),
    ("Balsa", "Natural", 150, 3.5, True),
    ("Cork", "Natural", 180, 0.03, True),
    ("Spruce", "Natural", 450, 10, False),
    ("Pine", "Natural", 500, 9, False),
    ("Plywood", "Natural", 600, 9, False),
    ("Oak", "Natural", 700, 12, False),
    ("Bamboo", "Natural", 700, 20, False),
    ("Bone", "Natural", 1900, 18, False),
]
df = pd.DataFrame(materials, columns=[MATERIAL, FAMILY, DENSITY, MODULUS, LANDMARK])

# Plot: reads only df and the constants above
family_order = df[FAMILY].dropna().unique().tolist()
palette = dict(zip(family_order, IMPRINT, strict=False))

# Family regions: the convex hull of each family's points, grown by a rounded margin in log space
angles = np.linspace(0, 2 * np.pi, 24, endpoint=False)
rim = np.column_stack([REGION_MARGIN[0] * np.cos(angles), REGION_MARGIN[1] * np.sin(angles)])
region_rows = []
label_rows = []
for family in family_order:
    subset = df[df[FAMILY] == family]
    pts = np.log10(subset[[DENSITY, MODULUS]].dropna().to_numpy(dtype=float))
    grown = (pts[:, None, :] + rim[None, :, :]).reshape(-1, 2)
    outline = grown[ConvexHull(grown).vertices]
    for x, y in outline:
        region_rows.append({FAMILY: family, DENSITY: 10**x, MODULUS: 10**y})
    top = outline[:, 1].max()
    label_x, label_y = LABEL_AT.get(family, (10 ** pts[:, 0].mean(), 10 ** (top + 0.14)))
    label_rows.append({FAMILY: family, DENSITY: label_x, MODULUS: label_y})

df_regions = pd.DataFrame(region_rows)
df_labels = pd.DataFrame(label_rows)
for frame in (df, df_regions, df_labels):
    frame[FAMILY] = pd.Categorical(frame[FAMILY], categories=family_order, ordered=True)

# Landmark names beside their points
df_landmarks = df[df[LANDMARK]].copy()
df_landmarks["dx"] = [LANDMARK_NUDGES.get(m, (0.04, 0.0))[0] for m in df_landmarks[MATERIAL]]
df_landmarks["dy"] = [LANDMARK_NUDGES.get(m, (0.04, 0.0))[1] for m in df_landmarks[MATERIAL]]
df_landmarks[DENSITY] = 10 ** (np.log10(df_landmarks[DENSITY]) + df_landmarks["dx"])
df_landmarks[MODULUS] = 10 ** (np.log10(df_landmarks[MODULUS]) + df_landmarks["dy"])

# E/ρ guide lines: log10(E) = log10(ρ) + log10(C), slope 1 in log-log space
guide_labels_df = pd.DataFrame(
    {
        DENSITY: GUIDE_LABEL_X,
        MODULUS: [c * GUIDE_LABEL_X * 2.2 for c in GUIDE_INDEX],
        "label": [f"E/ρ = {c:g}" for c in GUIDE_INDEX],
    }
)

# A tick at every decade, spanning every region
x_log = np.log10(df_regions[DENSITY])
y_log = np.log10(df_regions[MODULUS])
x_breaks = [10.0**k for k in range(int(np.floor(x_log.min())), int(np.ceil(x_log.max())) + 1)]
y_breaks = [10.0**k for k in range(int(np.floor(y_log.min())), int(np.ceil(y_log.max())) + 1)]

title = "scatter-ashby-material · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=DENSITY, y=MODULUS))
    # E/ρ guide lines (behind data)
    + geom_abline(
        intercept=np.log10(GUIDE_INDEX).tolist(), slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5
    )
    + geom_text(
        guide_labels_df,
        aes(x=DENSITY, y=MODULUS, label="label"),
        size=8,
        color=INK_MUTED,
        fontstyle="italic",
        ha="left",
        va="bottom",
        angle=0,
        show_legend=False,
    )
    # Family regions: closed envelopes that follow their points
    + geom_polygon(df_regions, aes(fill=FAMILY, group=FAMILY), alpha=0.2, color=INK_SOFT, size=0.3)
    # Scatter points
    + geom_point(aes(color=FAMILY), size=1.8, alpha=0.9, stroke=0.3)
    + scale_x_log10(breaks=x_breaks, labels=lambda v: [f"{b:g}" for b in v])
    + scale_y_log10(breaks=y_breaks, labels=lambda v: [f"{b:g}" for b in v])
    + scale_color_manual(values=palette, limits=family_order, guide=None)
    + scale_fill_manual(values=palette, limits=family_order, guide=None)
    + labs(
        x=DENSITY, y=MODULUS, title=title, subtitle="Density vs. stiffness · dashed lines: constant E/ρ in GPa·m³/kg"
    )
    # Landmark materials, named at their points (left- and right-aligned labels in two layers)
    + geom_text(
        df_landmarks[df_landmarks["dx"] > 0],
        aes(x=DENSITY, y=MODULUS, label=MATERIAL),
        size=8,
        color=INK_SOFT,
        ha="left",
        show_legend=False,
    )
    + geom_text(
        df_landmarks[df_landmarks["dx"] <= 0],
        aes(x=DENSITY, y=MODULUS, label=MATERIAL),
        size=8,
        color=INK_SOFT,
        ha="right",
        show_legend=False,
    )
    # Family names beside their regions: the color key
    + geom_text(
        df_labels, aes(x=DENSITY, y=MODULUS, label=FAMILY), size=10, fontweight="bold", color=INK, show_legend=False
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        plot_subtitle=element_text(size=9, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_position="none",
        panel_grid_minor=element_blank(),
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.12),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.3),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
