"""anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
from scipy.stats import gaussian_kde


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
VARIABLES = ["Length (mm)", "Width (mm)", "Area (cm²)", "Dry Mass (mg)"]  # role: variable_
LENGTH, WIDTH, AREA, MASS = VARIABLES
STAND = "Tree Stand"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("leaves.csv")
rng = np.random.default_rng(42)
# per stand: length range (mm), dry mass at the smallest leaf (mg), mass gained per cm² of area
stands = {"South Slope": (50, 80, 105, 9.5), "North Slope": (65, 95, 155, 4.6), "Valley Floor": (75, 105, 185, 3.8)}
blocks = []
for name, (len_low, len_high, mass_base, slope) in stands.items():
    length = rng.uniform(len_low, len_high, 50)
    width = 0.6 * length * rng.normal(1, 0.05, 50)
    area = 0.7 * length * width / 100
    mass = mass_base + slope * (area - area.min()) + rng.normal(0, 7, 50)
    blocks.append(pd.DataFrame({LENGTH: length, WIDTH: width, AREA: area, MASS: mass, STAND: name}))
df = pd.concat(blocks, ignore_index=True)

# Plot: reads only df and the constants above
groups = df[STAND].unique().tolist()

# Scatter layer: one block per (row variable, column variable) pair, off-diagonal only
scatter_df = pd.concat(
    [
        pd.DataFrame({"x": df[vx], "y": df[vy], "var_x": vx, "var_y": vy, STAND: df[STAND]})
        for vy in VARIABLES
        for vx in VARIABLES
        if vx != vy
    ],
    ignore_index=True,
)


# Diagonal layer: a Gaussian KDE per group, drawn inside the variable's own range
diag_blocks = []
for var in VARIABLES:
    low, high = df[var].min(), df[var].max()
    grid = np.linspace(low - 0.1 * (high - low), high + 0.1 * (high - low), 200)
    curves = {g: gaussian_kde(df.loc[df[STAND] == g, var].dropna().to_numpy())(grid) for g in groups}
    scale = DENSITY_SHARE * (high - low) / max(c.max() for c in curves.values())
    diag_blocks.extend(
        pd.DataFrame({"x": grid, "base": low, "top": low + curves[g] * scale, "var_x": var, "var_y": var, STAND: g})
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
    plot_margin_left=0.08,
    plot_margin_bottom=0.05,
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT, size=0.3),
    plot_title=element_text(size=9.6, face="bold", ha="center", color=INK),
    strip_background=element_blank(),
    strip_text=element_blank(),
    legend_position="top",
    legend_direction="horizontal",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_text=element_text(size=9, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
)

plot = (
    ggplot(scatter_df, aes(x="x", y="y", color=STAND, fill=STAND))
    + geom_point(size=0.9, alpha=0.65, stroke=0)
    + geom_ribbon(
        aes(x="x", ymin="base", ymax="top", fill=STAND), data=diag_df, color="none", alpha=0.35, inherit_aes=False
    )
    + geom_line(aes(x="x", y="top", color=STAND), data=diag_df, size=0.5, inherit_aes=False)
    + facet_grid("var_y ~ var_x", scales="free")
    + scale_x_continuous(breaks=breaks_extended(n=4))
    + scale_y_continuous(breaks=breaks_extended(n=4))
    + scale_color_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + guides(color="legend", fill="none")
    + labs(title="Tree Leaves · scatter-matrix · python · plotnine · anyplot.ai", x="", y="", color=STAND)
    + theme_minimal()
    + anyplot_theme
)

# Variable names along the left and bottom edges (plotnine has no strip switch)
fig = plot.draw()
n = len(VARIABLES)
fig.savefig(
    f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG
)  # first save runs the layout engine, so panel positions are final
panels = np.array(plot.axs).reshape(n, n)
for i, var in enumerate(VARIABLES):
    bottom = panels[-1, i].get_position()
    left = panels[i, 0].get_position()
    fig.text(
        (bottom.x0 + bottom.x1) / 2,
        bottom.y0 - 0.04,
        var,
        ha="center",
        va="top",
        fontsize=8,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        left.x0 - 0.065,
        (left.y0 + left.y1) / 2,
        var,
        ha="right",
        va="center",
        rotation=90,
        fontsize=8,
        fontweight="bold",
        color=INK,
    )
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
