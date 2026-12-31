"""anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
    geom_line,
    geom_point,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    guides,
    labs,
    layer_tooltips,
    scale_fill_manual,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme-adaptive chrome (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint categorical palette (theme-independent)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
OFFSET = 0.002  # strain offset of the yield-point construction (0.2 % offset method)

# Columns: set these to your table's column names
STRAIN = "Engineering strain"  # role: strain
STRESS = "Engineering stress (MPa)"  # role: stress_mpa
REGION = "Deformation region"  # role: extra
REGION_ELASTIC = "Elastic"
REGION_PLASTIC = "Plastic (strain hardening)"
REGION_NECKING = "Necking"

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
youngs_modulus = 210000  # MPa, mild steel
yield_strength = 250  # MPa
uts = 420  # MPa
uts_strain = 0.22
fracture_strain = 0.35
fracture_stress = 290  # MPa
plateau_end = 0.015
yield_strain = OFFSET + yield_strength / youngs_modulus  # where the 0.2 % offset line meets the plateau

strain_elastic = np.linspace(0, yield_strength / youngs_modulus, 40)
stress_elastic = youngs_modulus * strain_elastic

strain_plateau = np.linspace(yield_strength / youngs_modulus, plateau_end, 50)[1:]
stress_plateau = np.full(strain_plateau.size, float(yield_strength))

# Hardening rises steeply, then levels off to zero slope at the UTS (about 375 MPa at 0.10)
strain_hardening = np.linspace(plateau_end, uts_strain, 120)[1:]
progress = (strain_hardening - plateau_end) / (uts_strain - plateau_end)
stress_hardening = yield_strength + (uts - yield_strength) * (1 - (1 - progress) ** 2.48)

# Necking: stress falls faster and faster from the UTS to fracture
strain_necking = np.linspace(uts_strain, fracture_strain, 60)[1:]
stress_necking = uts - (uts - fracture_stress) * ((strain_necking - uts_strain) / (fracture_strain - uts_strain)) ** 2

strain_all = np.concatenate([strain_elastic, strain_plateau, strain_hardening, strain_necking])
df = pd.DataFrame(
    {
        STRAIN: strain_all,
        STRESS: np.concatenate([stress_elastic, stress_plateau, stress_hardening, stress_necking]),
        REGION: np.select(
            [strain_all <= yield_strain, strain_all <= uts_strain],
            [REGION_ELASTIC, REGION_PLASTIC],
            default=REGION_NECKING,
        ),
    }
)

# Plot: reads only df and the constants above
x_max = df[STRAIN].max()
y_max = df[STRESS].max()
y_top = y_max * 1.2

# Key points from rules over the curve: slope of the elastic region, offset-line crossing, highest stress, last row
elastic = df[df[STRESS] < 0.5 * y_max]
elastic_modulus = np.polyfit(elastic[STRAIN], elastic[STRESS], 1)[0]
offset_stress = elastic_modulus * (df[STRAIN] - OFFSET)
crossed = (df[STRAIN] > OFFSET) & (offset_stress >= df[STRESS])
yield_row = df.loc[crossed.idxmax()]
uts_row = df.loc[df[STRESS].idxmax()]
fracture_row = df.iloc[-1]

# Offset line: parallel to the elastic slope, from the strain axis to just past the curve
offset_end = yield_row[STRESS] * 1.12
offset_strain = np.linspace(OFFSET, OFFSET + offset_end / elastic_modulus, 20)
df_offset = pd.DataFrame({STRAIN: offset_strain, STRESS: elastic_modulus * (offset_strain - OFFSET)})
offset_anchor = 0.45 * yield_row[STRESS]
offset_anchor_strain = OFFSET + offset_anchor / elastic_modulus

# Region bands, spanning each region's strain range
band_edges = [0, yield_row[STRAIN], uts_row[STRAIN], x_max]
df_bands = pd.DataFrame(
    {"xmin": band_edges[:-1], "xmax": band_edges[1:], REGION: [REGION_ELASTIC, REGION_PLASTIC, REGION_NECKING]}
)
df_bands["ymin"] = 0
df_bands["ymax"] = y_top
df_region_labels = pd.DataFrame(
    {"x": (df_bands["xmin"] + df_bands["xmax"]) / 2, "y": y_max * 1.15, "label": df_bands[REGION]}
)

KEY_POINT = "Key point"
df_points = pd.DataFrame(
    {
        STRAIN: [yield_row[STRAIN], uts_row[STRAIN], fracture_row[STRAIN]],
        STRESS: [yield_row[STRESS], uts_row[STRESS], fracture_row[STRESS]],
        KEY_POINT: ["Yield", "UTS", "Fracture"],
    }
)

# Callouts: label positions are fractions of the data ranges, hjust 0 = text starts at x
label_dx = np.array([0.06, 0.043, -0.05]) * x_max
label_dy = np.array([-0.2, 0.025, -0.12]) * y_max
df_callouts = pd.DataFrame(
    {
        "x": np.concatenate([df_points[STRAIN] + label_dx, [0.017 * x_max, offset_anchor_strain + 0.05 * x_max]]),
        "y": np.concatenate([df_points[STRESS] + label_dy, [0.1 * y_max, offset_anchor]]),
        "label": [
            f"Yield Point\n({yield_row[STRESS]:.0f} MPa)",
            f"UTS ({uts_row[STRESS]:.0f} MPa)",
            "Fracture",
            f"E = {elastic_modulus / 1000:.0f} GPa",
            f"{OFFSET:.1%} offset",
        ],
        "hjust": [0, 0, 0.5, 0, 0],
    }
)

# Connectors from the key points and from the offset line to their labels
gap = 0.93
df_segments = pd.DataFrame(
    {
        "x": np.concatenate([df_points[STRAIN], [offset_anchor_strain]]),
        "y": np.concatenate([df_points[STRESS], [offset_anchor]]),
        "xend": np.concatenate([df_points[STRAIN] + gap * label_dx, [df_callouts["x"].iloc[-1] - 0.006 * x_max]]),
        "yend": np.concatenate([df_points[STRESS] + gap * label_dy, [offset_anchor]]),
    }
)

# Fixed Imprint hues per element, identical in both themes
color_curve = IMPRINT_PALETTE[0]
color_offset = IMPRINT_PALETTE[5]
fill_values = {
    REGION_ELASTIC: IMPRINT_PALETTE[2],
    REGION_PLASTIC: IMPRINT_PALETTE[3],
    REGION_NECKING: IMPRINT_PALETTE[6],
    "Yield": IMPRINT_PALETTE[1],
    "UTS": IMPRINT_PALETTE[4],
    "Fracture": IMPRINT_PALETTE[7],
}

plot = (
    ggplot()
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill=REGION),
        data=df_bands,
        alpha=0.16,
        color="transparent",
    )
    + scale_fill_manual(values=fill_values)
    + geom_line(
        aes(x=STRAIN, y=STRESS),
        data=df,
        color=color_curve,
        size=1.6,
        tooltips=layer_tooltips().line(f"Strain: @{{{STRAIN}}}").line(f"Stress: @{{{STRESS}}} MPa"),
    )
    + geom_line(aes(x=STRAIN, y=STRESS), data=df_offset, color=color_offset, size=1.0, linetype="dashed")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=df_segments, color=INK_MUTED, size=0.5, linetype="dotted"
    )
    + geom_point(
        aes(x=STRAIN, y=STRESS, fill=KEY_POINT),
        data=df_points,
        color=PAGE_BG,
        size=5.5,
        shape=21,
        stroke=1.4,
        tooltips=layer_tooltips()
        .line(f"@{{{KEY_POINT}}}")
        .line(f"Strain: @{{{STRAIN}}}")
        .line(f"Stress: @{{{STRESS}}} MPa"),
    )
    + guides(fill="none")
    + geom_text(aes(x="x", y="y", label="label", hjust="hjust"), data=df_callouts, size=4.2, color=INK)
    + geom_text(aes(x="x", y="y", label="label"), data=df_region_labels, size=4.6, color=INK_MUTED, fontface="italic")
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
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
