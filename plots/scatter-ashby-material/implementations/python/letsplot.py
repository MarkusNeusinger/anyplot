"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    guides,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_log10,
    scale_y_log10,
    theme,
    theme_minimal,
)
from scipy.spatial import ConvexHull


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#D8D7D0" if THEME == "light" else "#3A3A36"
FILL_ALPHA = 0.22 if THEME == "light" else 0.30

# Imprint palette — 7 canonical positions for 7 material families (insertion order: Metals first)
IMPRINT_7 = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477"]

# Constants
PERFORMANCE_INDICES = (1e-3, 1e-2, 1e-1)  # guide lines of constant E / rho, in GPa per kg/m^3
ENVELOPE_MARGIN = 0.07  # envelope reaches this many decades past the outermost points of its family

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Density (kg/m^3) vs Young's modulus (GPa) at typical handbook values of common engineering materials
families = {
    "Metals": {
        "density": [2700, 4500, 7800, 7900, 8900, 8400, 11340, 7200, 19300, 7300],
        "modulus": [69, 116, 210, 193, 117, 200, 16, 170, 79, 50],
        "names": [
            "Aluminum",
            "Titanium",
            "Steel",
            "Stainless Steel",
            "Copper",
            "Nickel Alloy",
            "Lead",
            "Cast Iron",
            "Gold",
            "Tin Alloy",
        ],
    },
    "Polymers": {
        "density": [950, 1400, 1150, 900, 1380, 1050, 1410, 1300],
        "modulus": [0.9, 3.0, 2.8, 1.5, 2.8, 3.2, 3.1, 3.6],
        "names": ["Polyethylene", "PVC", "Nylon", "Polypropylene", "PET", "Polystyrene", "Acetal", "PEEK"],
    },
    "Ceramics": {
        "density": [3980, 3200, 2500, 6000, 2400, 3100, 15600, 3980],
        "modulus": [380, 310, 70, 205, 70, 410, 600, 400],
        "names": [
            "Alumina",
            "Silicon Nitride",
            "Glass",
            "Zirconia",
            "Porcelain",
            "Silicon Carbide",
            "Tungsten Carbide",
            "Sapphire",
        ],
    },
    "Composites": {
        "density": [1600, 1900, 1400, 1800, 1550, 1300, 2000, 1800],
        "modulus": [140, 40, 70, 15, 100, 30, 200, 25],
        "names": [
            "CFRP",
            "GFRP",
            "Aramid/Epoxy",
            "Sheet Molding",
            "Carbon/PEEK",
            "Flax/Epoxy",
            "Boron/Epoxy",
            "Glass/Vinyl Ester",
        ],
    },
    "Elastomers": {
        "density": [920, 1250, 1100, 1500, 1050, 1150, 1300],
        "modulus": [0.005, 0.01, 0.003, 0.02, 0.002, 0.008, 0.015],
        "names": ["Natural Rubber", "Neoprene", "Silicone", "Fluorocarbon", "Butyl Rubber", "EPDM", "Polyurethane"],
    },
    "Foams": {
        "density": [30, 60, 120, 200, 45, 100],
        "modulus": [0.001, 0.01, 0.05, 0.2, 0.005, 0.03],
        "names": ["Polyurethane Foam", "Polystyrene Foam", "PVC Foam", "Metallic Foam", "PE Foam", "Phenolic Foam"],
    },
    "Natural Materials": {
        "density": [650, 700, 130, 1900, 180, 700, 500],
        "modulus": [12, 12, 3, 20, 0.03, 20, 9],
        "names": ["Oak", "Maple", "Balsa", "Bone", "Cork", "Bamboo", "Pine"],
    },
}

landmarks = {"Steel", "Aluminum", "CFRP", "Balsa", "Cork"}  # well-known materials named at their points

rows = []
for family, props in families.items():
    for d, m, name in zip(props["density"], props["modulus"], props["names"], strict=True):
        rows.append({MATERIAL: name, FAMILY: family, DENSITY: d, MODULUS: m, LANDMARK: name in landmarks})

df = pd.DataFrame(rows)

# Plot
family_names = list(df[FAMILY].unique())

# Rounded convex envelope per family: the convex hull of its points in log space, grown by a
# fixed margin (hull points offset along a small circle, then hulled again)
envelope_rows = []
label_rows = []
leader_rows = []
ring = np.linspace(0, 2 * np.pi, 24, endpoint=False)
ring_offsets = ENVELOPE_MARGIN * np.column_stack([np.cos(ring), np.sin(ring)])
# Label positions in log10 (density, modulus), one per family in order (cycled for other tables),
# chosen in the gaps between outlines and guide lines
LABEL_CHAR = 0.0155  # half width of one label character in decades, leaders stop at the label edge
LABEL_HALF_HEIGHT = 0.09  # half height of a label in decades
label_spots = [(4.05, 0.3), (3.5, 0.0), (2.85, 2.75), (2.6, 2.2), (3.5, -2.2), (2.6, -1.9), (2.0, 1.3)]
for i, family in enumerate(family_names):
    sub = df[df[FAMILY] == family].dropna(subset=[DENSITY, MODULUS])
    log_pts = np.log10(sub[[DENSITY, MODULUS]].astype(float).values)
    cx, cy = log_pts.mean(axis=0)
    grown = (log_pts[:, None, :] + ring_offsets[None, :, :]).reshape(-1, 2)
    hull = grown[ConvexHull(grown).vertices]
    for px, py in hull:
        envelope_rows.append({FAMILY: family, DENSITY: 10**px, MODULUS: 10**py})
    lab_x, lab_y = label_spots[i % len(label_spots)]
    label_rows.append({FAMILY: family, DENSITY: 10**lab_x, MODULUS: 10**lab_y})
    # Dotted leader from the family centre to the edge of its displaced label
    gap_x, gap_y = cx - lab_x, cy - lab_y
    stop = 1.15 * min(LABEL_CHAR * len(family) / max(abs(gap_x), 1e-9), LABEL_HALF_HEIGHT / max(abs(gap_y), 1e-9))
    leader_rows.append(
        {"x": 10**cx, "y": 10**cy, "xend": 10 ** (lab_x + stop * gap_x), "yend": 10 ** (lab_y + stop * gap_y)}
    )

df_envelopes = pd.DataFrame(envelope_rows)
df_labels = pd.DataFrame(label_rows)
df_leaders = pd.DataFrame(leader_rows)

# Landmark names sit just right of their points (label moved, point stays at its value)
df_landmarks = df[df[LANDMARK]].copy()
df_landmarks[DENSITY] = df_landmarks[DENSITY] * 1.12

# Axis limits: points and envelopes fully inside, with a small margin
x_lo, x_hi = df_envelopes[DENSITY].min() / 1.15, df_envelopes[DENSITY].max() * 1.15
y_lo = min(df_envelopes[MODULUS].min(), df[MODULUS].min()) / 1.3
y_hi = df_envelopes[MODULUS].max() * 1.3

# Performance index guide lines E = index * density, clipped to the axis box
superscript = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
guide_rows = []
for index in PERFORMANCE_INDICES:
    d0 = max(x_lo, y_lo / index)
    d1 = min(x_hi, y_hi / index)
    guide_rows.append(
        {
            "x": d0,
            "y": index * d0,
            "xend": d1,
            "yend": index * d1,
            "lx": d0 * 1.25,
            "ly": index * d0 * 1.25 * 1.4,
            "label": f"E/ρ = 10{f'{np.log10(index):.0f}'.translate(superscript)}",
        }
    )
guide_df = pd.DataFrame(guide_rows)

title = "scatter-ashby-material · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    # Performance index guide lines (E/rho = constant, slope=1 on log-log axes)
    + geom_segment(
        data=guide_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK_MUTED, size=0.4, linetype="dashed"
    )
    # Guide line labels (same muted color, angled to follow the slope)
    + geom_text(data=guide_df, mapping=aes(x="lx", y="ly", label="label"), size=5, color=INK_MUTED, angle=38, hjust=0)
    # Rounded convex envelopes per family, outlined in the family color
    + geom_polygon(
        data=df_envelopes,
        mapping=aes(x=DENSITY, y=MODULUS, fill=FAMILY, color=FAMILY),
        alpha=FILL_ALPHA,
        size=0.8,
        show_legend=False,
    )
    # Individual material data points with interactive tooltips; shape encodes family for CVD safety
    + geom_point(
        data=df,
        mapping=aes(x=DENSITY, y=MODULUS, color=FAMILY, shape=FAMILY),
        size=3.5,
        alpha=0.88,
        tooltips=layer_tooltips()
        .title(f"@{{{MATERIAL}}}")
        .line(f"Family|@{{{FAMILY}}}")
        .line(f"Density|@{{{DENSITY}}}")
        .line(f"Modulus|@{{{MODULUS}}}")
        .min_width(180),
    )
    # Dotted leader lines from envelope centre to displaced labels
    + geom_segment(
        data=df_leaders,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        color=INK_MUTED,
        size=0.4,
        linetype="dotted",
    )
    # Bold family name labels
    + geom_text(
        data=df_labels,
        mapping=aes(x=DENSITY, y=MODULUS, label=FAMILY),
        size=5,
        color=INK,
        fontface="bold",
        label_padding=0.3,
    )
    # Names of the well-known materials, beside their points
    + geom_text(data=df_landmarks, mapping=aes(x=DENSITY, y=MODULUS, label=MATERIAL), size=5, color=INK_SOFT, hjust=0)
    + scale_x_log10(name=DENSITY, limits=[x_lo, x_hi])
    + scale_y_log10(name=MODULUS, limits=[y_lo, y_hi])
    + scale_color_manual(values=IMPRINT_7, name=FAMILY)
    + scale_fill_manual(values=IMPRINT_7)
    + scale_shape_manual(values=[16, 17, 15, 3, 8, 5, 4], name=FAMILY)
    + guides(fill="none", color="none", shape="none")
    + labs(title=title, subtitle="Young’s Modulus vs Density — dashed guide lines: constant E/ρ in GPa/(kg/m³)")
    + theme_minimal()
    + theme(
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=11, color=INK_SOFT),
        plot_margin=[30, 40, 20, 20],
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(size=10, face="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        panel_grid_major=element_line(size=0.25, color=GRID_COLOR),
        panel_grid_minor=element_blank(),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="transparent"),
        axis_line=element_line(color=INK_SOFT, size=0.3),
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
