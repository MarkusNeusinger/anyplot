""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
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
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_log10,
    scale_y_log10,
    stat_ellipse,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — all eight positions, one per material family in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Label offsets (x, y) in decades for the classic Ashby families, clear of the crowded upper right:
# Ceramics well above the Metals cluster, Metals right and slightly down, Composites below both.
# A family not listed here is labeled at its centroid.
LABEL_NUDGES = {"Ceramics": (-0.20, 0.42), "Metals": (0.28, -0.22), "Composites": (-0.15, -0.42), "Foams": (-0.15, 0.0)}

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data — Density (kg/m³) vs. Young's Modulus (GPa) for common engineering materials
np.random.seed(42)

families = {
    "Metals": {"density": (2700, 8900), "modulus": (45, 400), "n": 30},
    "Ceramics": {"density": (2200, 4500), "modulus": (150, 450), "n": 20},
    "Polymers": {"density": (900, 1500), "modulus": (0.2, 4.0), "n": 25},
    "Composites": {"density": (1400, 2200), "modulus": (15, 200), "n": 20},
    "Elastomers": {"density": (900, 1300), "modulus": (0.001, 0.1), "n": 18},
    "Foams": {"density": (25, 300), "modulus": (0.001, 0.3), "n": 18},
}

materials = []
for family, props in families.items():
    log_d_min = np.log10(props["density"][0])
    log_d_max = np.log10(props["density"][1])
    log_m_min = np.log10(props["modulus"][0])
    log_m_max = np.log10(props["modulus"][1])
    density = 10 ** np.random.uniform(log_d_min, log_d_max, props["n"])
    modulus = 10 ** np.random.uniform(log_m_min, log_m_max, props["n"])
    for i, (d, m) in enumerate(zip(density, modulus, strict=True)):
        materials.append({MATERIAL: f"{family} {i + 1}", FAMILY: family, DENSITY: d, MODULUS: m})

df = pd.DataFrame(materials)

# Plot: reads only df and the constants above
family_order = df[FAMILY].dropna().unique().tolist()

# Label positions — group centroids in log space with nudges to reduce upper-right crowding
label_rows = []
for family in family_order:
    subset = df[df[FAMILY] == family]
    cx = np.log10(subset[DENSITY].values).mean()
    cy = np.log10(subset[MODULUS].values).mean()

    nudge_x, nudge_y = LABEL_NUDGES.get(family, (0.0, 0.0))
    label_rows.append({FAMILY: family, DENSITY: 10 ** (cx + nudge_x), MODULUS: 10 ** (cy + nudge_y)})

df_labels = pd.DataFrame(label_rows)
palette = dict(zip(family_order, IMPRINT, strict=False))

df[FAMILY] = pd.Categorical(df[FAMILY], categories=family_order, ordered=True)
df_labels[FAMILY] = pd.Categorical(df_labels[FAMILY], categories=family_order, ordered=True)

# E/ρ performance index guide lines: log10(E) = log10(ρ) + log10(C), slope=1 in log-log space
guide_intercepts = [np.log10(c) for c in [0.001, 0.1, 10]]
guide_labels_df = pd.DataFrame(
    {
        DENSITY: [18.0, 18.0, 18.0],
        MODULUS: [18 * 0.001, 18 * 0.1, 18 * 10],
        "label": ["E/ρ = 0.001", "E/ρ = 0.1", "E/ρ = 10"],
    }
)

title = "scatter-ashby-material · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=DENSITY, y=MODULUS))
    # E/ρ guide lines (behind data)
    + geom_abline(intercept=guide_intercepts[0], slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5)
    + geom_abline(intercept=guide_intercepts[1], slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5)
    + geom_abline(intercept=guide_intercepts[2], slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5)
    + geom_text(
        guide_labels_df,
        aes(x=DENSITY, y=MODULUS, label="label"),
        size=2.5,
        color=INK_MUTED,
        fontstyle="italic",
        ha="left",
        va="bottom",
        show_legend=False,
    )
    # Family envelope ellipses — idiomatic plotnine for material region boundaries
    + stat_ellipse(
        aes(fill=FAMILY, group=FAMILY),
        geom="polygon",
        level=0.90,
        alpha=0.12,
        color=INK_SOFT,
        size=0.3,
        linetype="solid",
    )
    # Scatter points
    + geom_point(aes(color=FAMILY), size=2.5, alpha=0.8, stroke=0.3)
    + scale_x_log10()
    + scale_y_log10()
    + scale_color_manual(values=palette, name=FAMILY)
    + scale_fill_manual(values=palette)
    + labs(x=DENSITY, y=MODULUS, title=title, subtitle="Density vs. stiffness · E/ρ performance index lines")
    # Family name labels at nudged centroids
    + geom_text(
        df_labels, aes(x=DENSITY, y=MODULUS, label=FAMILY), size=3.5, fontweight="bold", color=INK, show_legend=False
    )
    + guides(color=guide_legend(override_aes={"size": 3, "alpha": 1}), fill="none")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        plot_subtitle=element_text(size=9, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_key=element_rect(fill=PAGE_BG, color=PAGE_BG),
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
