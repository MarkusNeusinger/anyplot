"""anyplot.ai
swarm-basic: Basic Swarm Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the installed plotnine package

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_point,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TREATMENT = "Treatment Group"  # role: category
BIOMARKER = "Biomarker Level (ng/mL)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("biomarkers.csv")
rng = np.random.default_rng(42)
groups = {"Placebo": (45, 12, 50), "Low Dose": (55, 10, 45), "Medium Dose": (68, 8, 55), "High Dose": (75, 6, 40)}
df = pd.DataFrame(
    {
        TREATMENT: np.repeat(list(groups), [n for _, _, n in groups.values()]),
        BIOMARKER: np.concatenate([rng.normal(mean, std, n) for mean, std, n in groups.values()]).clip(20, 100),
    }
)


# Plot: reads only df and the constants above
def beeswarm_offsets(values, y_span, panel_h=3.4, panel_w=7.0, x_span=4.0, diameter=0.062):
    """Sideways offsets (x units): each point, in value order, takes the smallest offset that clears its neighbors."""
    ys = (np.asarray(values) - np.min(values)) / y_span * panel_h  # inches
    placed_x, placed_y, offsets = [], [], np.zeros(len(ys))
    for i in np.argsort(ys):
        for step in range(400):
            dx = np.ceil(step / 2) * (0.04 * diameter) * (1 if step % 2 else -1)
            near = np.hypot(np.array(placed_x) - dx, np.array(placed_y) - ys[i]) < diameter if placed_x else []
            if not np.any(near):
                break
        placed_x.append(dx)
        placed_y.append(ys[i])
        offsets[i] = dx / panel_w * x_span
    return offsets


categories = df[TREATMENT].unique().tolist()
y_span = df[BIOMARKER].max() - df[BIOMARKER].min()
df["x_num"] = df[TREATMENT].map({name: i for i, name in enumerate(categories)}).astype(float)
for name in categories:
    mask = df[TREATMENT] == name
    df.loc[mask, "x_num"] += beeswarm_offsets(df.loc[mask, BIOMARKER].to_numpy(), y_span)

medians = df.groupby(TREATMENT, sort=False)[BIOMARKER].median().reset_index()
medians["x_num"] = np.arange(len(medians), dtype=float)

plot = (
    ggplot(df, aes(x="x_num", y=BIOMARKER, color=TREATMENT))
    + geom_point(size=2.2, alpha=0.8)
    + geom_point(
        medians, aes(x="x_num", y=BIOMARKER), size=4, shape="D", color=INK, fill="none", stroke=0.9, inherit_aes=False
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=categories)
    + scale_x_continuous(breaks=list(range(len(categories))), labels=categories)
    + labs(x=TREATMENT, y=BIOMARKER, title="swarm-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.08),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.04),
        axis_ticks_major=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        plot_title=element_text(color=INK, size=12),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
