"""anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-09
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_grid,
    geom_line,
    geom_point,
    geom_ribbon,
    ggplot,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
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

# Constants
DENSITY_SHARE = 0.85  # share of a diagonal cell's variable range that the tallest density curve fills

# Columns: set these to your table's column names
VARIABLES = ["Sepal Length (cm)", "Sepal Width (cm)", "Petal Length (cm)", "Petal Width (cm)"]  # role: variable_
SPECIES = "Species"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
rng = np.random.default_rng(42)
means = {"setosa": [5.0, 3.4, 1.5, 0.25], "versicolor": [5.9, 2.8, 4.3, 1.3], "virginica": [6.6, 3.0, 5.5, 2.0]}
spreads = {"setosa": [0.35, 0.4, 0.2, 0.1], "versicolor": [0.5, 0.3, 0.5, 0.2], "virginica": [0.6, 0.3, 0.5, 0.3]}
blocks = []
for name in means:
    block = pd.DataFrame(rng.normal(means[name], spreads[name], size=(50, len(VARIABLES))), columns=VARIABLES)
    block[SPECIES] = name
    blocks.append(block)
df = pd.concat(blocks, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[SPECIES].unique().tolist()

# Scatter layer: one block per (row variable, column variable) pair, off-diagonal only
scatter_df = pd.concat(
    [
        pd.DataFrame({"x": df[vx], "y": df[vy], "var_x": vx, "var_y": vy, SPECIES: df[SPECIES]})
        for vy in VARIABLES
        for vx in VARIABLES
        if vx != vy
    ],
    ignore_index=True,
)


# Diagonal layer: a Gaussian KDE per group, drawn inside the variable's own range
def density_curve(values, grid):
    bandwidth = values.std(ddof=1) * len(values) ** (-1 / 5)
    return np.exp(-0.5 * ((grid[:, None] - values[None, :]) / bandwidth) ** 2).sum(axis=1)


diag_blocks = []
for var in VARIABLES:
    low, high = df[var].min(), df[var].max()
    grid = np.linspace(low - 0.1 * (high - low), high + 0.1 * (high - low), 200)
    curves = {g: density_curve(df.loc[df[SPECIES] == g, var].dropna().to_numpy(), grid) for g in groups}
    scale = DENSITY_SHARE * (high - low) / max(c.max() for c in curves.values())
    diag_blocks.extend(
        pd.DataFrame({"x": grid, "base": low, "top": low + curves[g] * scale, "var_x": var, "var_y": var, SPECIES: g})
        for g in groups
    )
diag_df = pd.concat(diag_blocks, ignore_index=True)

for frame in (scatter_df, diag_df):
    frame["var_x"] = pd.Categorical(frame["var_x"], categories=VARIABLES, ordered=True)
    frame["var_y"] = pd.Categorical(frame["var_y"], categories=VARIABLES, ordered=True)

anyplot_theme = theme(
    figure_size=(6, 6),
    text=element_text(size=7),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.2, alpha=0.10),
    panel_grid_minor=element_blank(),
    panel_border=element_rect(color=INK_SOFT, fill=None, size=0.4),
    panel_spacing=0.02,
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT, size=0.3),
    plot_title=element_text(size=12, face="bold", ha="center", color=INK),
    strip_background=element_blank(),
    strip_text_x=element_text(size=8, face="bold", color=INK),
    strip_text_y=element_text(size=7, face="bold", color=INK, angle=-90),
    legend_position="top",
    legend_direction="horizontal",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=9, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
)

plot = (
    ggplot(scatter_df, aes(x="x", y="y", color=SPECIES, fill=SPECIES))
    + geom_point(size=0.9, alpha=0.65, stroke=0)
    + geom_ribbon(
        aes(x="x", ymin="base", ymax="top", fill=SPECIES), data=diag_df, color="none", alpha=0.35, inherit_aes=False
    )
    + geom_line(aes(x="x", y="top", color=SPECIES), data=diag_df, size=0.5, inherit_aes=False)
    + facet_grid("var_y ~ var_x", scales="free")
    + scale_x_continuous(breaks=breaks_extended(n=4))
    + scale_y_continuous(breaks=breaks_extended(n=4))
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + guides(color="legend", fill="none")
    + labs(title="scatter-matrix · python · plotnine · anyplot.ai", x="", y="", color=SPECIES)
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
