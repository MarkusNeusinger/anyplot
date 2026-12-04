"""anyplot.ai
radar-basic: Basic Radar Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os
import sys


# Prevent this file from shadowing the plotnine library when run from its own directory
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != os.path.abspath(os.path.dirname(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_polygon,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "#C8C8C0" if THEME == "light" else "#4A4A44"

IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RING_STEP = 20  # spacing of the gridline rings on the 0-100 value scale
CATEGORY = "category"  # role: category
SERIES = "series"  # role: series
VALUES = ["value"]  # role: value
X, Y, GROUP, LABEL = "x", "y", "group", "label"  # derived plotting columns

# Data — employee performance metrics
df = pd.DataFrame(
    {
        CATEGORY: ["Technical", "Communication", "Leadership", "Creativity", "Teamwork", "Problem Solving"] * 2,
        SERIES: ["Alice"] * 6 + ["Bob"] * 6,
        VALUES[0]: [85, 70, 60, 90, 75, 80, 70, 85, 75, 65, 90, 70],
    }
)

# Plot
categories = df[CATEGORY].unique().tolist()
groups = df[SERIES].unique().tolist()
n = len(categories)
r_max = math.ceil(df[VALUES[0]].max() / RING_STEP) * RING_STEP
ring_values = list(range(RING_STEP, r_max + 1, RING_STEP))
spoke_angle = {cat: i * 2 * math.pi / n - math.pi / 2 for i, cat in enumerate(categories)}

# Cartesian coordinates, each polygon closed by repeating its first point
data_df = df.assign(angle=df[CATEGORY].map(spoke_angle))
data_df[X] = data_df[VALUES[0]] * np.cos(data_df["angle"])
data_df[Y] = data_df[VALUES[0]] * np.sin(data_df["angle"])
data_df["order"] = data_df.groupby(SERIES).cumcount()
poly_df = pd.concat([data_df, data_df[data_df["order"] == 0].assign(order=n)]).sort_values([SERIES, "order"])

# Gridlines (concentric rings) and spokes
ring_angles = np.linspace(0, 2 * math.pi, 101)
grid_df = pd.DataFrame(
    [(r * math.cos(a), r * math.sin(a), r) for r in ring_values for a in ring_angles], columns=[X, Y, GROUP]
)
spoke_df = pd.DataFrame(
    [(k * (r_max + 5) * math.cos(a), k * (r_max + 5) * math.sin(a), a) for a in spoke_angle.values() for k in (0, 1)],
    columns=[X, Y, GROUP],
)

# Category labels just outside the outer ring
label_df = pd.DataFrame(
    {
        LABEL: categories,
        X: [(r_max + 15) * math.cos(a) for a in spoke_angle.values()],
        Y: [(r_max + 15) * math.sin(a) for a in spoke_angle.values()],
    }
)

# Ring value labels in the gap between the first two spokes
gap_angle = math.pi / n - math.pi / 2
ring_label_df = pd.DataFrame(
    {
        LABEL: [str(r) for r in ring_values],
        X: [r * math.cos(gap_angle) for r in ring_values],
        Y: [r * math.sin(gap_angle) for r in ring_values],
    }
)
lim = r_max * 1.17

plot = (
    ggplot()
    + geom_path(aes(x=X, y=Y, group=GROUP), data=grid_df, color=GRID_COLOR, size=0.25, linetype="dashed")
    + geom_path(aes(x=X, y=Y, group=GROUP), data=spoke_df, color=GRID_COLOR, size=0.25)
    + geom_polygon(aes(x=X, y=Y, fill=SERIES, group=SERIES), data=poly_df, alpha=0.25)
    + geom_path(aes(x=X, y=Y, color=SERIES, group=SERIES), data=poly_df, size=0.75)
    + geom_point(aes(x=X, y=Y, color=SERIES), data=data_df, size=2.5)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=label_df, size=8, color=INK)
    + geom_text(aes(x=X, y=Y, label=LABEL), data=ring_label_df, size=8, color=INK_SOFT)
    + scale_fill_manual(values=IMPRINT, limits=groups)
    + scale_color_manual(values=IMPRINT, limits=groups)
    + scale_x_continuous(limits=(-lim, lim))
    + scale_y_continuous(limits=(-lim, lim))
    + coord_fixed(ratio=1)
    + labs(title="radar-basic · python · plotnine · anyplot.ai", fill="Employee", color="Employee")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, weight="bold", color=INK),
        legend_position=(0.99, 0.99),
        legend_justification=(1, 1),
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_margin=8,
        legend_key_width=24,
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
