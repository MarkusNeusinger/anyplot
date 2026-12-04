"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_label,
    geom_line,
    geom_segment,
    ggplot,
    ggsize,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave
from scipy.optimize import brentq


LetsPlot.setup_html()

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_COLOR = "#D5D4CC" if THEME == "light" else "#2A2A26"

# Imprint palette
CURVE_COLOR = "#009E73"  # Imprint position 1 — main energy curve
EA_COLOR = "#AE3030"  # Imprint position 5 (matte red) — activation energy barrier
DH_COLOR = "#4467A3"  # Imprint position 3 (blue) — enthalpy change

# Columns: set these to your table's column names
REACTION_COORDINATE = "reaction_coordinate"  # role: reaction_coordinate
ENERGY = "energy"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol.
# A smooth step from the reactant to the product level plus one Gaussian barrier;
# the barrier height is solved so that the maximum is exactly the transition-state energy.
reactant_energy, transition_energy, product_energy = 50.0, 120.0, 20.0
x = np.linspace(0, 1, 400)
t = np.clip((x - 0.45) / 0.35, 0, 1)
base = reactant_energy + (product_energy - reactant_energy) * t**3 * (t * (6 * t - 15) + 10)
barrier = np.exp(-0.5 * ((x - 0.40) / 0.09) ** 2)
height = brentq(lambda h: (base + h * barrier).max() - transition_energy, 0, 500)
df = pd.DataFrame({REACTION_COORDINATE: x, ENERGY: base + height * barrier})

# Plot
reactant = df[ENERGY].iloc[0]
product = df[ENERGY].iloc[-1]
peak = df[ENERGY].max()
peak_x = df.loc[df[ENERGY].idxmax(), REACTION_COORDINATE]
x_min, x_max = df[REACTION_COORDINATE].min(), df[REACTION_COORDINATE].max()
span = peak - product
ea = peak - reactant
delta_h = product - reactant

# Horizontal reference dashed lines at reactant and product energy levels
hline_df = pd.DataFrame(
    {"x": [x_min, x_min], "xend": [x_max, x_max], "y": [reactant, product], "yend": [reactant, product]}
)

# Double-headed arrows whose tips sit exactly on the levels they measure
ea_x = x_min + 0.22 * (x_max - x_min)
ea_arrow_df = pd.DataFrame({"x": [ea_x, ea_x], "y": [reactant, peak], "xend": [ea_x, ea_x], "yend": [peak, reactant]})
dh_x = x_min + 0.88 * (x_max - x_min)
dh_arrow_df = pd.DataFrame(
    {"x": [dh_x, dh_x], "y": [reactant, product], "xend": [dh_x, dh_x], "yend": [product, reactant]}
)

# Title font scaling (57 chars < 67 baseline → no scaling needed)
title_str = "line-reaction-coordinate · python · letsplot · anyplot.ai"
n = len(title_str)
default_fontsize = 16
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(11, round(default_fontsize * ratio))

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major_y=element_line(color=GRID_COLOR, size=0.4),
    panel_grid_minor=element_blank(),
    panel_grid_major_x=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_text_x=element_blank(),
    axis_ticks_x=element_blank(),
    axis_line_x=element_line(color=INK_SOFT, size=0.5),
    axis_line_y=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=title_fontsize, hjust=0.5),
    legend_position="none",
)

plot = (
    ggplot(df, aes(x=REACTION_COORDINATE, y=ENERGY))
    + geom_area(fill=CURVE_COLOR, alpha=0.08)
    + geom_segment(
        data=hline_df, mapping=aes(x="x", xend="xend", y="y", yend="yend"), linetype="dashed", color=INK_MUTED, size=0.7
    )
    + geom_line(color=CURVE_COLOR, size=2.5)
    + geom_segment(
        data=ea_arrow_df,
        mapping=aes(x="x", xend="xend", y="y", yend="yend"),
        color=EA_COLOR,
        size=1.3,
        arrow=arrow(length=10, type="open"),
    )
    + geom_segment(
        data=dh_arrow_df,
        mapping=aes(x="x", xend="xend", y="y", yend="yend"),
        color=DH_COLOR,
        size=1.3,
        arrow=arrow(length=10, type="open"),
    )
    + geom_label(
        data=pd.DataFrame(
            {"x": [x_min + 0.08 * (x_max - x_min)], "y": [reactant - 0.09 * span], "label": ["Reactants\n50 kJ/mol"]}
        ),
        mapping=aes(x="x", y="y", label="label"),
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_padding=0.4,
        label_r=0.3,
        label_size=0,
    )
    + geom_label(
        data=pd.DataFrame({"x": [peak_x], "y": [peak + 0.09 * span], "label": ["Transition State\n120 kJ/mol"]}),
        mapping=aes(x="x", y="y", label="label"),
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_padding=0.4,
        label_r=0.3,
        label_size=0,
    )
    + geom_label(
        data=pd.DataFrame(
            {"x": [x_min + 0.92 * (x_max - x_min)], "y": [product - 0.09 * span], "label": ["Products\n20 kJ/mol"]}
        ),
        mapping=aes(x="x", y="y", label="label"),
        size=4.5,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_padding=0.4,
        label_r=0.3,
        label_size=0,
    )
    + geom_label(
        data=pd.DataFrame({"x": [ea_x], "y": [(reactant + peak) / 2], "label": [f"Ea = {ea:.0f} kJ/mol"]}),
        mapping=aes(x="x", y="y", label="label"),
        size=4.0,
        color="#F0EFE8",
        fill=EA_COLOR,
        alpha=0.9,
        label_padding=0.5,
        label_r=0.3,
        label_size=0,
        fontface="bold",
    )
    + geom_label(
        data=pd.DataFrame({"x": [dh_x], "y": [(reactant + product) / 2], "label": [f"ΔH = {delta_h:.0f} kJ/mol"]}),
        mapping=aes(x="x", y="y", label="label"),
        size=4.0,
        color="#F0EFE8",
        fill=DH_COLOR,
        alpha=0.9,
        label_padding=0.5,
        label_r=0.3,
        label_size=0,
        fontface="bold",
    )
    + scale_x_continuous(name="Reaction Coordinate", breaks=[], expand=[0.02, 0.02])
    + scale_y_continuous(name="Potential Energy (kJ/mol)", limits=[0, peak * 1.2])
    + labs(title=title_str)
    + ggsize(800, 450)
    + anyplot_theme
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
