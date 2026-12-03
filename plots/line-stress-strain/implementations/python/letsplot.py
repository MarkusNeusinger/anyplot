"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: letsplot 4.11.0 | Python 3.13.15
Quality: pending | Updated: 2026-08-17
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme-adaptive chrome (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (theme-independent data colors)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CONSTRUCTION_GREY = "#6B6A63"  # fixed neutral for the offset construction line, identical in both themes

# Constants
OFFSET = 0.002  # strain offset of the yield construction (0.2 % offset method)
HARDENING_RISE = 1.04  # strain hardening starts once stress exceeds the yield plateau by this factor

# Columns: set these to your table's column names
STRAIN = "Engineering Strain"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: mild steel tensile test simulation; replace with your own table, for example df = pd.read_csv("tensile.csv")
np.random.seed(42)
youngs_modulus = 210000  # MPa
yield_strength = 250  # MPa
uts = 400  # MPa
fracture_strain = 0.35
uts_strain = 0.22
yield_strain = yield_strength / youngs_modulus

strain_elastic = np.linspace(0, yield_strain, 60)
stress_elastic = youngs_modulus * strain_elastic

strain_plateau = np.linspace(yield_strain, 0.015, 20)
stress_plateau = yield_strength + np.random.normal(0, 1.5, 20)

strain_hardening = np.linspace(0.015, uts_strain, 120)
stress_hardening = yield_strength + (uts - yield_strength) * (
    1 - np.exp(-8 * (strain_hardening - 0.015) / (uts_strain - 0.015))
)
stress_hardening += np.random.normal(0, 1.0, 120)

strain_necking = np.linspace(uts_strain, fracture_strain, 60)
stress_necking = uts - (uts - 280) * ((strain_necking - uts_strain) / (fracture_strain - uts_strain)) ** 1.5
stress_necking += np.random.normal(0, 1.5, 60)

df = pd.DataFrame(
    {
        STRAIN: np.concatenate([strain_elastic, strain_plateau, strain_hardening, strain_necking]),
        STRESS: np.concatenate([stress_elastic, stress_plateau, stress_hardening, stress_necking]),
    }
)

# Plot
strain_max = df[STRAIN].max()
stress_max = df[STRESS].max()

# Elastic modulus: the steepest secant of the curve is its elastic slope
modulus = (df[STRESS] / df[STRAIN].where(df[STRAIN] > 0)).max()

# Yield point: first row where the curve meets the line parallel to the elastic slope, shifted by OFFSET
yield_row = (df[STRESS] <= modulus * (df[STRAIN] - OFFSET)).idxmax()
yield_x, yield_y = df.loc[yield_row, STRAIN], df.loc[yield_row, STRESS]

# Strain hardening begins where stress leaves the yield plateau; necking begins at the UTS
hardening_x = df.loc[yield_row:].loc[lambda t: t[STRESS] > HARDENING_RISE * yield_y, STRAIN].iloc[0]
uts_row = (
    df[STRESS].rolling(9, center=True, min_periods=1).mean().idxmax()
)  # smoothed, so scatter on the plateau doesn't pick the row
uts_x, uts_y = df.loc[uts_row, STRAIN], df.loc[uts_row, STRESS]
fracture_row = df[STRAIN].idxmax()
fracture_x, fracture_y = df.loc[fracture_row, STRAIN], df.loc[fracture_row, STRESS]

key_points = df.loc[[yield_row, uts_row, fracture_row]]
key_colors = [IMPRINT_PALETTE[1], IMPRINT_PALETTE[4], IMPRINT_PALETTE[2]]

# 0.2 % offset line: parallel to the elastic slope, from the strain axis up to just past the yield point
offset_x = np.linspace(OFFSET, OFFSET + 1.12 * yield_y / modulus, 30)
offset_y = modulus * (offset_x - OFFSET)
offset_anchor_y = 0.42 * stress_max
offset_anchor_x = OFFSET + offset_anchor_y / modulus

# Callouts: anchor on the curve -> dotted connector -> label
callout_anchor_x = [yield_x, uts_x, fracture_x, offset_anchor_x]
callout_anchor_y = [yield_y, uts_y, fracture_y, offset_anchor_y]
callout_end_x = [yield_x + 0.1 * strain_max, uts_x, fracture_x - 0.108 * strain_max, 0.045 * strain_max]
callout_end_y = [
    yield_y - 0.05 * stress_max,
    uts_y + 0.045 * stress_max,
    fracture_y - 0.055 * stress_max,
    offset_anchor_y,
]
callout_x = [yield_x + 0.105 * strain_max, uts_x, fracture_x - 0.137 * strain_max, 0.05 * strain_max]
callout_y = [yield_y - 0.07 * stress_max, uts_y + 0.07 * stress_max, fracture_y - 0.075 * stress_max, offset_anchor_y]
callout_label = [f"Yield Point\n({yield_y:.0f} MPa)", f"UTS ({uts_y:.0f} MPa)", "Fracture", f"0.2% offset ({OFFSET})"]
callout_hjust = [0, 0.5, 0.5, 0]

# Region bands: elastic (incl. yield plateau), strain hardening, necking
band_edges = [0, hardening_x, uts_x, fracture_x]
band_colors = [IMPRINT_PALETTE[5], IMPRINT_PALETTE[3], IMPRINT_PALETTE[6]]
band_top = 1.18 * stress_max
band_label_x = [(a + b) / 2 for a, b in zip(band_edges[:-1], band_edges[1:], strict=True)]

offset_line = pd.DataFrame({STRAIN: offset_x, STRESS: offset_y})
curve_tooltips = layer_tooltips().line(f"Strain: @{{{STRAIN}}}").line(f"Stress: @{{{STRESS}}} MPa")

plot = ggplot(df, aes(x=STRAIN, y=STRESS))

# Region bands with their labels
for x0, x1, color, label, label_x in zip(
    band_edges[:-1], band_edges[1:], band_colors, ["Elastic", "Strain Hardening", "Necking"], band_label_x, strict=True
):
    plot += geom_rect(xmin=x0, xmax=x1, ymin=0.0, ymax=band_top, fill=color, alpha=0.16, color="transparent")
    plot += geom_text(x=label_x, y=0.94 * band_top, label=label, size=4.6, color=INK_SOFT, fontface="italic")

plot += geom_line(data=df, color=IMPRINT_PALETTE[0], size=1.6, tooltips=curve_tooltips)
plot += geom_line(data=offset_line, color=CONSTRUCTION_GREY, size=0.9, linetype="dashed")

# Key points, dotted connectors and callout labels
for ax, ay, ex, ey, lx, ly, label, hjust in zip(
    callout_anchor_x,
    callout_anchor_y,
    callout_end_x,
    callout_end_y,
    callout_x,
    callout_y,
    callout_label,
    callout_hjust,
    strict=True,
):
    plot += geom_segment(x=ax, y=ay, xend=ex, yend=ey, color=CONSTRUCTION_GREY, size=0.5, linetype="dotted")
    plot += geom_text(x=lx, y=ly, label=label, size=4.2, color=INK, hjust=hjust)

for row, color in zip(key_points.index, key_colors, strict=True):
    plot += geom_point(
        data=key_points.loc[[row]], fill=color, color=PAGE_BG, size=5.5, shape=21, stroke=1.4, tooltips=curve_tooltips
    )

# Elastic modulus as the slope of the elastic region
plot += geom_text(
    x=0.017 * strain_max,
    y=0.2 * stress_max,
    label=f"E = {modulus / 1000:.0f} GPa",
    size=4.0,
    color=INK_SOFT,
    hjust=0,
    fontface="italic",
)

plot = (
    plot
    + labs(x=STRAIN, y=STRESS, title="line-stress-strain · python · letsplot · anyplot.ai")
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK, face="bold"),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_border=element_blank(),
        axis_ticks=element_blank(),
        axis_ticks_length=0,
        plot_margin=[15, 20, 10, 10],
    )
)

# Save
export_ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, filename=f"plot-{THEME}.html", path=".")
