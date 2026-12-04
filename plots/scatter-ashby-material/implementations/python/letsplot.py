"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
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
ENVELOPE_MARGIN = 1.08  # envelope reaches 8 % past the farthest point of its family

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young’s Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Density (kg/m^3) vs Young's modulus (GPa) for common engineering materials
np.random.seed(42)

families = {
    "Metals": {
        "density": [2700, 4500, 7800, 7900, 8900, 8400, 11340, 7200, 19300, 7300],
        "modulus": [69, 116, 200, 193, 117, 200, 16, 170, 79, 105],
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
        "density": [950, 1400, 1200, 1050, 1300, 1150, 1420, 1780],
        "modulus": [0.9, 2.8, 3.5, 2.3, 3.0, 1.3, 3.3, 3.9],
        "names": ["Polyethylene", "PVC", "Nylon", "Polypropylene", "PET", "Polystyrene", "Acetal", "PEEK"],
    },
    "Ceramics": {
        "density": [3980, 3200, 2200, 5680, 2500, 3100, 6000, 3900],
        "modulus": [380, 310, 70, 210, 65, 270, 200, 350],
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
        "density": [1600, 2000, 1500, 1800, 1550, 1400, 1700, 1900],
        "modulus": [140, 45, 70, 25, 60, 30, 90, 50],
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
        "density": [30, 60, 120, 200, 45, 100, 160],
        "modulus": [0.001, 0.01, 0.05, 0.2, 0.005, 0.03, 0.1],
        "names": [
            "Polyurethane Foam",
            "Polystyrene Foam",
            "PVC Foam",
            "Metallic Foam",
            "PE Foam",
            "Phenolic Foam",
            "Syntactic Foam",
        ],
    },
    "Natural Materials": {
        "density": [600, 700, 500, 1500, 1000, 800, 650],
        "modulus": [12, 14, 9, 30, 5, 10, 11],
        "names": ["Oak", "Maple", "Balsa", "Bone", "Cork", "Bamboo", "Pine"],
    },
}

# Small scatter noise for visual spread
rows = []
for family, props in families.items():
    for d, m, name in zip(props["density"], props["modulus"], props["names"], strict=True):
        noise_d = np.exp(np.random.normal(0, 0.05))
        noise_m = np.exp(np.random.normal(0, 0.05))
        rows.append({MATERIAL: name, FAMILY: family, DENSITY: round(d * noise_d), MODULUS: float(f"{m * noise_m:.3g}")})

df = pd.DataFrame(rows)

# Plot
family_names = list(df[FAMILY].unique())

# Elliptical envelopes per family (eigendecomposition in log space)
envelope_rows = []
label_rows = []
leader_rows = []
theta = np.linspace(0, 2 * np.pi, 80, endpoint=False)
# Label offsets in log10 units, one per family in order (cycled for other tables)
label_offsets = [(0.0, 0.5), (0.3, -0.25), (-0.3, 0.45), (-0.3, 0.5), (0.4, -0.05), (-0.15, 0.15), (-0.45, 0.35)]
for i, family in enumerate(family_names):
    sub = df[df[FAMILY] == family].dropna(subset=[DENSITY, MODULUS])
    log_x = np.log10(sub[DENSITY].astype(float).values)
    log_y = np.log10(sub[MODULUS].astype(float).values)
    cx, cy = log_x.mean(), log_y.mean()
    dx, dy = log_x - cx, log_y - cy
    cov = np.array([[np.mean(dx * dx), np.mean(dx * dy)], [np.mean(dx * dy), np.mean(dy * dy)]])
    eigvals, eigvecs = np.linalg.eigh(cov)
    semi = np.sqrt(np.maximum(eigvals, 0.01))
    coords = (np.column_stack([dx, dy]) @ eigvecs) / semi
    scale = np.sqrt((coords**2).sum(axis=1)).max() * ENVELOPE_MARGIN
    for t in theta:
        pt = eigvecs @ (semi * scale * np.array([np.cos(t), np.sin(t)]))
        envelope_rows.append({FAMILY: family, DENSITY: 10 ** (cx + pt[0]), MODULUS: 10 ** (cy + pt[1])})
    off_x, off_y = label_offsets[i % len(label_offsets)]
    label_rows.append({FAMILY: family, DENSITY: 10 ** (cx + off_x), MODULUS: 10 ** (cy + off_y)})
    # Dotted leader from the family centre to its displaced label
    leader_rows.append({"x": 10**cx, "y": 10**cy, "xend": 10 ** (cx + off_x), "yend": 10 ** (cy + off_y)})

df_envelopes = pd.DataFrame(envelope_rows)
df_labels = pd.DataFrame(label_rows)
df_leaders = pd.DataFrame(leader_rows)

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
    # Elliptical envelopes per family
    + geom_polygon(data=df_envelopes, mapping=aes(x=DENSITY, y=MODULUS, fill=FAMILY), alpha=FILL_ALPHA)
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
    + scale_x_log10(name=DENSITY, limits=[x_lo, x_hi])
    + scale_y_log10(name=MODULUS, limits=[y_lo, y_hi])
    + scale_color_manual(values=IMPRINT_7, name=FAMILY)
    + scale_fill_manual(values=IMPRINT_7)
    + scale_shape_manual(values=[16, 17, 15, 3, 8, 5, 4], name=FAMILY)
    + guides(fill="none")
    + labs(title=title, subtitle="Young’s Modulus vs Density — Material Selection Landscape")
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
