"""anyplot.ai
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ELLIPSE_LEVEL = 0.90  # share of each family's points the envelope should hold
GUIDE_INDICES = [0.001, 0.1, 10]  # constant E/ρ performance indices (GPa per kg/m³)

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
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
    density = 10 ** np.random.uniform(np.log10(props["density"][0]), np.log10(props["density"][1]), props["n"])
    modulus = 10 ** np.random.uniform(np.log10(props["modulus"][0]), np.log10(props["modulus"][1]), props["n"])
    for i, (d, m) in enumerate(zip(density, modulus, strict=True), start=1):
        materials.append({MATERIAL: f"{family} {i}", FAMILY: family, DENSITY: d, MODULUS: m})

df = pd.DataFrame(materials)

# Plot: reads only df and the constants above
groups = df[FAMILY].dropna().unique().tolist()
palette = {group: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, group in enumerate(groups)}
df[FAMILY] = pd.Categorical(df[FAMILY], categories=groups, ordered=True)

# Family labels sit just above the top of each 90 % envelope, centred on the family's centroid in log space
chi2_level = -2 * np.log(1 - ELLIPSE_LEVEL)  # chi-square quantile for 2 degrees of freedom
stats = {}
for group in groups:
    log_pts = np.log10(df.loc[df[FAMILY] == group, [DENSITY, MODULUS]].to_numpy())
    stats[group] = (log_pts.mean(axis=0), np.sqrt(chi2_level * log_pts[:, 1].var(ddof=1)))
label_rows = []
for group, (centre, half_height) in stats.items():
    # A family with a close, higher neighbour takes its label below the envelope, so neighbours don't collide
    crowded = any(
        abs(other[0] - centre[0]) < 0.5 and 0 < other[1] - centre[1] < 0.4
        for o, (other, _) in stats.items()
        if o != group
    )
    y = centre[1] - half_height - 0.12 if crowded else centre[1] + half_height + 0.12
    label_rows.append({FAMILY: group, DENSITY: 10 ** centre[0], MODULUS: 10**y})
df_labels = pd.DataFrame(label_rows)
df_labels[FAMILY] = pd.Categorical(df_labels[FAMILY], categories=groups, ordered=True)

# E/ρ guide lines: log10(E) = log10(ρ) + log10(index), slope 1 on the log-log axes; labels at the left edge
x_left = df[DENSITY].min() * 0.45
guide_labels_df = pd.DataFrame(
    {
        DENSITY: [x_left] * len(GUIDE_INDICES),
        MODULUS: [x_left * index for index in GUIDE_INDICES],
        "label": [f"E/ρ = {index:g}" for index in GUIDE_INDICES],
    }
)

title = "scatter-ashby-material · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=DENSITY, y=MODULUS))
    # E/ρ guide lines (behind data)
    + geom_abline(intercept=np.log10(GUIDE_INDICES), slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5)
    + geom_text(
        guide_labels_df,
        aes(x=DENSITY, y=MODULUS, label="label"),
        size=5.5,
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
        level=ELLIPSE_LEVEL,
        alpha=0.12,
        color=INK_SOFT,
        size=0.3,
        linetype="solid",
    )
    # Scatter points
    + geom_point(aes(color=FAMILY), size=2.5, alpha=0.8, stroke=0.3)
    + scale_x_log10(labels=lambda values: [f"{v:,.0f}" for v in values])
    + scale_y_log10(labels=lambda values: [f"{v:g}" if v < 1 else f"{v:,.0f}" for v in values])
    + scale_color_manual(values=palette, limits=groups)
    + scale_fill_manual(values=palette, limits=groups)
    + labs(title=title, subtitle="Density vs. stiffness · E/ρ performance index lines")
    # Family name labels above each envelope
    + geom_text(
        df_labels, aes(x=DENSITY, y=MODULUS, label=FAMILY), size=8, fontweight="bold", color=INK, show_legend=False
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
