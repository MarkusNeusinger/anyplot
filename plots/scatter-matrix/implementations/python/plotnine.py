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
DENSITY_HEIGHT = 0.85  # the tallest diagonal curve reaches this share of the variable's range

# Columns: set these to your table's column names
SEPAL_LENGTH = "Sepal Length (cm)"  # role: variables
SEPAL_WIDTH = "Sepal Width (cm)"  # role: extra
PETAL_LENGTH = "Petal Length (cm)"  # role: extra
PETAL_WIDTH = "Petal Width (cm)"  # role: extra
SPECIES = "Species"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("iris.csv")
np.random.seed(42)
groups = ["setosa", "versicolor", "virginica"]
# (mean, standard deviation) per group, one entry per variable
params = {
    SEPAL_LENGTH: [(5.0, 0.35), (5.9, 0.5), (6.6, 0.6)],
    SEPAL_WIDTH: [(3.4, 0.4), (2.8, 0.3), (3.0, 0.3)],
    PETAL_LENGTH: [(1.5, 0.2), (4.3, 0.5), (5.5, 0.5)],
    PETAL_WIDTH: [(0.25, 0.1), (1.3, 0.2), (2.0, 0.3)],
}
columns = {SPECIES: np.repeat(groups, 50)}
for name, per_group in params.items():
    columns[name] = np.concatenate([np.random.normal(mean, sd, 50) for mean, sd in per_group])
df = pd.DataFrame(columns)

# Plot: reads only df and the constants above
VARIABLES = [c for c in df.columns if c != SPECIES]
order = df[SPECIES].unique().tolist()
spans = {v: (df[v].min(), df[v].max()) for v in VARIABLES}

# Off-diagonal cells: one block of (x, y) pairs per ordered pair of variables
scatter_df = pd.concat(
    [
        pd.DataFrame({"x": df[vx], "y": df[vy], "var_x": vx, "var_y": vy, SPECIES: df[SPECIES]})
        for vy in VARIABLES
        for vx in VARIABLES
        if vx != vy
    ]
)


def kde(values, grid):
    """Gaussian kernel density on a grid, bandwidth by Scott's rule."""
    bandwidth = values.std(ddof=1) * len(values) ** (-1 / 5)
    z = (grid[:, None] - values[None, :]) / bandwidth
    return np.exp(-0.5 * z**2).sum(axis=1) / (len(values) * bandwidth * np.sqrt(2 * np.pi))


# Diagonal cells: each variable's density per group, rescaled into the variable's own range
diag_blocks = []
for v in VARIABLES:
    lo, hi = spans[v]
    grid = np.linspace(lo, hi, 200)
    dens = {g: kde(df.loc[df[SPECIES] == g, v].to_numpy(), grid) for g in order}
    peak = max(d.max() for d in dens.values())
    for g in order:
        diag_blocks.append(
            pd.DataFrame(
                {
                    "x": grid,
                    "y": lo + dens[g] / peak * DENSITY_HEIGHT * (hi - lo),
                    "base": lo,
                    "var_x": v,
                    "var_y": v,
                    SPECIES: g,
                }
            )
        )
diag_df = pd.concat(diag_blocks)

# Keep the data's variable order for rows and columns
for frame in (scatter_df, diag_df):
    frame["var_x"] = pd.Categorical(frame["var_x"], categories=VARIABLES, ordered=True)
    frame["var_y"] = pd.Categorical(frame["var_y"], categories=VARIABLES, ordered=True)

# Style
title = "scatter-matrix · python · plotnine · anyplot.ai"
sparse_breaks = breaks_extended(n=3)
anyplot_theme = theme(
    figure_size=(6, 6),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.2, alpha=0.12),
    panel_grid_minor=element_blank(),
    panel_border=element_rect(color=INK_SOFT, fill="none", size=0.4),
    axis_line=element_blank(),
    axis_text=element_text(size=7, color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT, size=0.3),
    axis_title=element_blank(),
    plot_title=element_text(size=13, face="bold", color=INK),
    strip_text=element_blank(),
    strip_background=element_blank(),
    plot_margin_left=0.07,
    plot_margin_bottom=0.07,
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
    legend_position="right",
    panel_spacing=0.012,
)

plot = (
    ggplot(scatter_df, aes(x="x", y="y", color=SPECIES))
    + geom_point(size=0.9, alpha=0.55, stroke=0)
    + geom_ribbon(aes(x="x", ymin="base", ymax="y", fill=SPECIES), data=diag_df, alpha=0.35, color="none")
    + geom_line(aes(x="x", y="y", color=SPECIES), data=diag_df, size=0.6)
    + facet_grid("var_y ~ var_x", scales="free")
    + scale_x_continuous(breaks=sparse_breaks)
    + scale_y_continuous(breaks=sparse_breaks)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=order)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=order)
    + labs(title=title, color=SPECIES, fill=SPECIES)
    + theme_minimal()
    + anyplot_theme
)

# Save: variable names go along the left and bottom edges, outside the tick labels
fig = plot.draw()
# Panel block in figure fractions (left, right, bottom, top) as the layout above produces it
left, right, bottom, top = 0.092, 0.823, 0.098, 0.949
gap = 0.012  # the theme's panel_spacing
n = len(VARIABLES)
cell_w = (right - left - (n - 1) * gap) / n
cell_h = (top - bottom - (n - 1) * gap) / n
for k, name in enumerate(VARIABLES):
    fig.text(
        left + cell_w / 2 + k * (cell_w + gap),
        0.04,
        name,
        ha="center",
        va="center",
        fontsize=7,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.035,
        top - cell_h / 2 - k * (cell_h + gap),
        name,
        ha="center",
        va="center",
        rotation=90,
        fontsize=7,
        fontweight="bold",
        color=INK,
    )
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
