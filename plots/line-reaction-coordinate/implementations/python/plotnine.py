""" anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 79/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.interpolate import CubicSpline


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (hybrid-v3, 8 hues)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REACTION_COORD = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: smooth spline through schematic control points
control_x = np.array([0.0, 0.10, 0.20, 0.35, 0.50, 0.65, 0.80, 0.90, 1.0])
control_y = np.array([50.0, 50.0, 55.0, 90.0, 120.0, 85.0, 30.0, 20.0, 20.0])
cs = CubicSpline(control_x, control_y)
reaction_coord = np.linspace(0, 1, 300)
df = pd.DataFrame({REACTION_COORD: reaction_coord, ENERGY: cs(reaction_coord)})

# Plot: reads only df and the constants above
x_min, x_max = df[REACTION_COORD].min(), df[REACTION_COORD].max()
x_span = x_max - x_min


def at(frac):
    """Position along the reaction coordinate as a fraction of its range."""
    return x_min + frac * x_span


# Levels read from the curve: start, highest point, end
reactant_energy = df[ENERGY].iloc[0]
transition_idx = df[ENERGY].idxmax()
transition_energy = df[ENERGY].iloc[transition_idx]
product_energy = df[ENERGY].iloc[-1]
ea = transition_energy - reactant_energy
dh = product_energy - reactant_energy

key_points = df.iloc[[0, transition_idx, len(df) - 1]]

# Arrow positions — balanced within data range
ea_x = at(0.08)  # Ea arrow, left side
dh_x = at(0.82)  # ΔH arrow, right side (room for label before edge)

# Annotation colors from Imprint palette (semantic roles)
ea_color = IMPRINT_PALETTE[4]  # #AE3030 matte red — activation barrier (semantic: cost/warning)
dh_color = IMPRINT_PALETTE[2]  # #4467A3 blue — enthalpy change

# Horizontal dashed reference lines at reactant and product energy levels
hline_df = pd.DataFrame(
    {
        "x": [at(0.0), at(0.73)],
        "xend": [at(0.84), at(0.84)],
        "y": [reactant_energy, product_energy],
        "yend": [reactant_energy, product_energy],
    }
)

x_breaks = [at(f) for f in (0, 0.25, 0.5, 0.75, 1.0)]
x_labels = [f"{b:g}" if i % 2 == 0 else "" for i, b in enumerate(x_breaks)]

arrow_head = arrow(length=0.12, type="closed")

plot = (
    ggplot(df, aes(x=REACTION_COORD, y=ENERGY))
    # Dashed reference lines at reactant and product energy levels
    + geom_segment(
        hline_df,
        aes(x="x", y="y", xend="xend", yend="yend"),
        linetype="dashed",
        color=INK_MUTED,
        size=0.4,
        inherit_aes=False,
    )
    # Main energy curve — Imprint brand green (#009E73), first categorical series
    + geom_line(color=IMPRINT_PALETTE[0], size=1.5)
    # Key-point markers at reactant, transition state, product
    + geom_point(
        key_points,
        aes(x=REACTION_COORD, y=ENERGY),
        color=IMPRINT_PALETTE[0],
        fill=IMPRINT_PALETTE[0],
        size=3,
        inherit_aes=False,
    )
    # Ea double-headed arrow (reactant level ↔ transition state)
    + annotate(
        "segment",
        x=ea_x,
        xend=ea_x,
        y=reactant_energy + 3,
        yend=transition_energy - 3,
        color=ea_color,
        size=0.8,
        arrow=arrow_head,
    )
    + annotate(
        "segment",
        x=ea_x,
        xend=ea_x,
        y=transition_energy - 3,
        yend=reactant_energy + 3,
        color=ea_color,
        size=0.8,
        arrow=arrow_head,
    )
    + annotate(
        "text",
        x=ea_x + 0.04,
        y=(reactant_energy + transition_energy) / 2,
        label=f"Eₐ = {ea:.0f} kJ/mol",
        size=3.5,
        color=ea_color,
        ha="left",
        fontweight="bold",
    )
    # ΔH double-headed arrow (reactant level ↔ product level)
    + annotate(
        "segment",
        x=dh_x,
        xend=dh_x,
        y=reactant_energy - 2,
        yend=product_energy + 2,
        color=dh_color,
        size=0.8,
        arrow=arrow_head,
    )
    + annotate(
        "segment",
        x=dh_x,
        xend=dh_x,
        y=product_energy + 2,
        yend=reactant_energy - 2,
        color=dh_color,
        size=0.8,
        arrow=arrow_head,
    )
    + annotate(
        "text",
        x=dh_x + 0.03,
        y=(reactant_energy + product_energy) / 2,
        label=f"ΔH = {dh:.0f}\nkJ/mol".replace("-", "−"),
        size=3.5,
        color=dh_color,
        ha="left",
        fontweight="bold",
    )
    # State labels
    + annotate(
        "text",
        x=at(0.02),
        y=reactant_energy + 7,
        label=f"Reactants\n{reactant_energy:.0f} kJ/mol",
        size=3.5,
        color=INK,
        ha="left",
        va="bottom",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=df[REACTION_COORD].iloc[transition_idx],
        y=transition_energy + 6,
        label=f"Transition State\n{transition_energy:.0f} kJ/mol",
        size=3.5,
        color=INK,
        ha="center",
        va="bottom",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=at(0.93),
        y=product_energy - 5,
        label=f"Products\n{product_energy:.0f} kJ/mol",
        size=3.5,
        color=INK,
        ha="right",
        va="top",
        fontweight="bold",
    )
    + labs(title="line-reaction-coordinate · python · plotnine · anyplot.ai", x=REACTION_COORD, y=ENERGY)
    + scale_x_continuous(breaks=x_breaks, labels=x_labels, expand=(0.02, 0.08))
    + scale_y_continuous(limits=(0, transition_energy * 1.21), expand=(0.02, 0.02))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"b": 10}),
        axis_title_x=element_text(size=10, color=INK_SOFT, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=INK_SOFT, margin={"r": 8}),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        axis_ticks=element_blank(),
        plot_margin=0.04,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
