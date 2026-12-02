"""anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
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
DIMENSIONS = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: dimension_
SPECIES = "Iris species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
n = 50
cov = np.diag([0.25, 0.09, 0.25, 0.04])
setosa = np.random.multivariate_normal([5.01, 3.42, 1.46, 0.24], cov, size=n)
versicolor = np.random.multivariate_normal([5.94, 2.77, 4.26, 1.33], cov, size=n)
virginica = np.random.multivariate_normal([6.59, 2.97, 5.55, 2.03], cov, size=n)
df = pd.DataFrame(np.vstack([setosa, versicolor, virginica]), columns=DIMENSIONS)
df[SPECIES] = ["Setosa"] * n + ["Versicolor"] * n + ["Virginica"] * n
# Clip to realistic ranges
df[DIMENSIONS[0]] = df[DIMENSIONS[0]].clip(4.0, 8.5)
df[DIMENSIONS[1]] = df[DIMENSIONS[1]].clip(2.0, 4.5)
df[DIMENSIONS[2]] = df[DIMENSIONS[2]].clip(1.0, 7.0)
df[DIMENSIONS[3]] = df[DIMENSIONS[3]].clip(0.1, 2.8)

# Plot: reads only df and the constants above
# Normalize each dimension to 0-1 so no axis squeezes the others flat
span = df[DIMENSIONS].max() - df[DIMENSIONS].min()
norm = (df[DIMENSIONS] - df[DIMENSIONS].min()) / span
norm[SPECIES] = df[SPECIES]
norm["obs"] = np.arange(len(norm))

# Long format: one row per observation and axis
long = norm.melt(id_vars=["obs", SPECIES], value_vars=DIMENSIONS, var_name="dimension", value_name="value")
long["axis"] = long["dimension"].map({dim: i for i, dim in enumerate(DIMENSIONS)})
groups = df[SPECIES].unique().tolist()
axis_positions = list(range(len(DIMENSIONS)))

plot = (
    ggplot(long, aes(x="axis", y="value", group="obs", color=SPECIES))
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
