"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
    geom_line,
    geom_point,
    geom_vline,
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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Distance (km)", "Climb (m)", "Duration (min)", "Energy (kcal)"]  # role: dimension_
ROUTE = "Route type"  # role: category
DISTANCE, CLIMB, DURATION, ENERGY = DIMENSIONS

# Data: replace this block with your own table, for example df = pd.read_csv("routes.csv")
rng = np.random.default_rng(42)
n = 30
route_types = {
    # name: (mean distance km, sd, mean climb m, sd)
    "Valley": (6.5, 1.6, 70, 30),
    "Forest": (10.5, 2.0, 260, 70),
    "Mountain": (13.5, 2.4, 620, 130),
}
frames = []
for name, (dist_mean, dist_sd, climb_mean, climb_sd) in route_types.items():
    distance = rng.normal(dist_mean, dist_sd, n)
    climb = rng.normal(climb_mean, climb_sd, n)
    duration = 6.0 * distance + 0.06 * climb + rng.normal(0, 5, n)
    energy = 11.0 * duration + rng.normal(0, 40, n)
    frame = pd.DataFrame({DISTANCE: distance, CLIMB: climb, DURATION: duration, ENERGY: energy})
    frame[ROUTE] = name
    frames.append(frame)
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
# Normalize each dimension to 0-1 so no axis squeezes the others flat
span = df[DIMENSIONS].max() - df[DIMENSIONS].min()
norm = (df[DIMENSIONS] - df[DIMENSIONS].min()) / span
norm[ROUTE] = df[ROUTE]
norm["obs"] = np.arange(len(norm))

# Long format: one row per observation and axis
long = norm.melt(id_vars=["obs", ROUTE], value_vars=DIMENSIONS, var_name="dimension", value_name="value")
long["axis"] = long["dimension"].map({dim: i for i, dim in enumerate(DIMENSIONS)})
groups = df[ROUTE].unique().tolist()
axis_positions = list(range(len(DIMENSIONS)))

plot = (
    ggplot(long, aes(x="axis", y="value", group="obs", color=ROUTE))
    + geom_vline(xintercept=axis_positions, color=INK_SOFT, size=0.5, alpha=0.4)
    + geom_line(alpha=0.35, size=1.0)
    + geom_point(size=2.5, alpha=0.55)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_continuous(breaks=axis_positions, labels=[d.replace(" (", "\n(") for d in DIMENSIONS])
    + labs(x="Dimension", y="Normalized Value (0–1)", title="parallel-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=10),
        axis_text=element_text(color=INK_SOFT, size=8),
        axis_line=element_line(color=INK_SOFT, size=0.4),
        plot_title=element_text(color=INK, size=12),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
        text=element_text(size=7),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
