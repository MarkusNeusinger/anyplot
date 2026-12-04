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
    geom_label,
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

# Imprint categorical palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PERFORMANCE_INDICES = [0.001, 0.01, 0.1]  # E/rho values (GPa per kg/m³) of the dashed guide lines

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
palette = {family: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, family in enumerate(families)}

# Label placement in the unit square of the log-log panel: every label goes where the
# clearance to all points is largest, near its own family and clear of labels set before it
lx, ly = np.log10(df[DENSITY].to_numpy(dtype=float)), np.log10(df[MODULUS].to_numpy(dtype=float))
lx0, lx_span = np.nanmin(lx), np.nanmax(lx) - np.nanmin(lx)
ly0, ly_span = np.nanmin(ly), np.nanmax(ly) - np.nanmin(ly)
nx = (lx - lx0) / lx_span
ny = (ly - ly0) / ly_span
placed = []  # (x, y, half-width, half-height) of every label already set
steps = np.linspace(-0.45, 0.45, 46)
family_rows = []
for family in families:
    own = (df[FAMILY] == family).to_numpy()
    half_w, half_h = 0.0095 * len(family), 0.04
    cx, cy = np.nanmean(nx[own]), np.nanmean(ny[own])
    best = (-np.inf, cx, cy)
    for dx in steps:
        for dy in steps:
            x, y = cx + dx, cy + dy
            if not (half_w + 0.01 < x < 1 - half_w - 0.01 and half_h + 0.01 < y < 1 - half_h - 0.01):
                continue
            gap_x = np.maximum(np.abs(nx - x) - half_w, 0)
            gap_y = np.maximum(np.abs(ny - y) - half_h, 0)
            clearance = np.nanmin(np.hypot(gap_x, gap_y))
            crowd = sum(abs(x - px) < half_w + pw and abs(y - py) < half_h + ph for px, py, pw, ph in placed)
            score = min(clearance, 0.03) - 1.5 * np.hypot(dx, dy) - 100 * (clearance < 0.012) - 10 * crowd
            if score > best[0]:
                best = (score, x, y)
    placed.append((best[1], best[2], half_w, half_h))
    family_rows.append(
        {FAMILY: family, DENSITY: 10 ** (lx0 + best[1] * lx_span), MODULUS: 10 ** (ly0 + best[2] * ly_span)}
    )
df_labels = pd.DataFrame(family_rows)
df_labels[FAMILY] = pd.Categorical(df_labels[FAMILY], categories=families, ordered=True)

# E/rho guide lines: log10(E) = log10(rho) + log10(C), slope 1 in log-log space, labelled where the panel is emptiest
guide_rows = []
for index in PERFORMANCE_INDICES:
    text = f"E/ρ = {index:g}"
    half_w, half_h = 0.0085 * len(text), 0.036
    best = (-np.inf, 0.5, (lx0 + 0.5 * lx_span + np.log10(index) - ly0) / ly_span)
    for x in np.linspace(0.04, 0.96, 93):
        y = (lx0 + x * lx_span + np.log10(index) - ly0) / ly_span
        if not (half_h + 0.01 < y < 1 - half_h - 0.01 and half_w + 0.01 < x < 1 - half_w - 0.01):
            continue
        gap_x = np.maximum(np.abs(nx - x) - half_w, 0)
        gap_y = np.maximum(np.abs(ny - y) - half_h, 0)
        clearance = np.nanmin(np.hypot(gap_x, gap_y))
        crowd = sum(abs(x - px) < half_w + pw and abs(y - py) < half_h + ph for px, py, pw, ph in placed)
        score = min(clearance, 0.08) - 10 * crowd
        if score > best[0]:
            best = (score, x, y)
    placed.append((best[1], best[2], half_w, half_h))
    guide_rows.append(
        {DENSITY: 10 ** (lx0 + best[1] * lx_span), MODULUS: 10 ** (ly0 + best[2] * ly_span), "label": text}
    )
df_guides = pd.DataFrame(guide_rows)

title = "scatter-ashby-material · python · plotnine · anyplot.ai"

plot = (
    ggplot(df, aes(x=DENSITY, y=MODULUS))
    # E/rho guide lines (behind data), one layer for all indices
    + geom_abline(
        intercept=np.log10(PERFORMANCE_INDICES), slope=1, linetype="dashed", color=INK_MUTED, size=0.35, alpha=0.5
    )
    # Family envelopes as a stat layer: 90 % confidence ellipse per family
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
    + geom_label(
        df_guides,
        aes(x=DENSITY, y=MODULUS, label="label"),
        size=6.5,
        color=INK_MUTED,
        fill=PAGE_BG,
        fontstyle="italic",
        label_size=0,
        show_legend=False,
    )
    + geom_text(
        df_labels, aes(x=DENSITY, y=MODULUS, label=FAMILY), size=8, fontweight="bold", color=INK, show_legend=False
    )
    + scale_x_log10()
    + scale_y_log10()
    + scale_color_manual(values=palette, limits=families)
    + scale_fill_manual(values=palette, limits=families)
    + labs(title=title, subtitle="Density vs. stiffness · E/ρ performance index lines")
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
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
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
