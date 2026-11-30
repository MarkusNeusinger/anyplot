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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERFORMANCE_INDICES = [0.001, 0.1, 10]  # E/rho values (GPa per kg/m³) for the constant-stiffness-to-weight guide lines
TITLE = "scatter-ashby-material · python · plotnine · anyplot.ai"

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)
ranges = {
    "Metals": {"density": (2700, 8900), "modulus": (45, 400), "n": 30},
    "Ceramics": {"density": (2200, 4500), "modulus": (150, 450), "n": 20},
    "Polymers": {"density": (900, 1500), "modulus": (0.2, 4.0), "n": 25},
    "Composites": {"density": (1400, 2200), "modulus": (15, 200), "n": 20},
    "Elastomers": {"density": (900, 1300), "modulus": (0.001, 0.1), "n": 18},
    "Foams": {"density": (25, 300), "modulus": (0.001, 0.3), "n": 18},
}
rows = []
for name, props in ranges.items():
    density = 10 ** np.random.uniform(np.log10(props["density"][0]), np.log10(props["density"][1]), props["n"])
    modulus = 10 ** np.random.uniform(np.log10(props["modulus"][0]), np.log10(props["modulus"][1]), props["n"])
    for i, (d, m) in enumerate(zip(density, modulus, strict=True), start=1):
        rows.append({MATERIAL: f"{name} {i}", FAMILY: name, DENSITY: d, MODULUS: m})
df = pd.DataFrame(rows)

# Plot
families = df[FAMILY].dropna().unique().tolist()
df[FAMILY] = pd.Categorical(df[FAMILY], categories=families, ordered=True)
palette = dict(zip(families, IMPRINT_PALETTE, strict=False))

# Family labels sit at each family's log-space centroid, lifted by a share of its spread
log_df = pd.DataFrame({FAMILY: df[FAMILY], "lx": np.log10(df[DENSITY]), "ly": np.log10(df[MODULUS])})
by_family = log_df.groupby(FAMILY, observed=True, sort=False)
df_labels = pd.DataFrame(
    {
        FAMILY: pd.Categorical(families, categories=families, ordered=True),
        DENSITY: 10 ** by_family["lx"].mean().values,
        MODULUS: 10 ** (by_family["ly"].mean().values + 0.9 * by_family["ly"].std().values),
    }
)

# Guide lines: log10(E) = log10(rho) + log10(index), slope 1; labels sit at the left edge of the data
x_left = df[DENSITY].min()
guide_labels = pd.DataFrame(
    {
        DENSITY: x_left,
        MODULUS: [x_left * c for c in PERFORMANCE_INDICES],
        "label": [f"E/ρ = {c:g}" for c in PERFORMANCE_INDICES],
    }
)

plot = (
    ggplot(df, aes(x=DENSITY, y=MODULUS))
    # E/ρ guide lines (behind data)
    + geom_abline(intercept=np.log10(PERFORMANCE_INDICES), slope=1, linetype="dashed", color=INK_MUTED, size=0.35)
    + geom_text(
        guide_labels,
        aes(x=DENSITY, y=MODULUS, label="label"),
        size=5,
        color=INK_MUTED,
        fontstyle="italic",
        ha="left",
        va="bottom",
        show_legend=False,
    )
    # Family envelopes
    + stat_ellipse(
        aes(fill=FAMILY, group=FAMILY),
        geom="polygon",
        level=0.90,
        alpha=0.12,
        color=INK_SOFT,
        size=0.3,
        linetype="solid",
    )
    + geom_point(aes(color=FAMILY), size=2.5, alpha=0.8, stroke=0.3)
    + scale_x_log10()
    + scale_y_log10()
    + scale_color_manual(values=palette, limits=families)
    + scale_fill_manual(values=palette, limits=families)
    + labs(title=TITLE, subtitle="Density vs. stiffness · E/ρ performance index lines")
    + geom_text(
        df_labels, aes(x=DENSITY, y=MODULUS, label=FAMILY), size=6, fontweight="bold", color=INK, show_legend=False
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
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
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
