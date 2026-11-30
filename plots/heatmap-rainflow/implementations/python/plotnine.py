"""anyplot.ai
heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict with plotnine.py script and plotnine package
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

from plotnine import (  # noqa: E402
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    guide_colorbar,
    guides,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
ANYPLOT_AMBER = "#DDCC77"  # caution anchor — secondary cluster annotation

# Imprint sequential ramp for filled cells (fields stops, low → high count)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
CLUSTER_MEAN = 30  # centre of the secondary vibration-loading cluster (MPa)
CLUSTER_AMPLITUDE = 60  # (MPa)
CLUSTER_HALF_WIDTH = 25  # half-size of the highlighted box (MPa)

# Columns: set these to your table's column names
AMPLITUDE = "Stress Amplitude (MPa)"  # role: amplitude
MEAN = "Mean Stress (MPa)"  # role: mean
COUNT = "Cycle Count"  # role: count
LOG_COUNT = "Cycle Count (log₁₀)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("rainflow.csv")
np.random.seed(42)
amplitude_edges = np.linspace(0, 200, 21)
mean_edges = np.linspace(-100, 100, 21)
amplitude_centers = (amplitude_edges[:-1] + amplitude_edges[1:]) / 2
mean_centers = (mean_edges[:-1] + mean_edges[1:]) / 2

# Rainflow matrix: most cycles at low amplitude near zero mean
amp_grid, mean_grid = np.meshgrid(amplitude_centers, mean_centers, indexing="ij")
cycle_rate = np.exp(-0.03 * amp_grid) * np.exp(-0.0005 * mean_grid**2)
cycle_counts = np.random.poisson(lam=cycle_rate * 500)

# Secondary cluster at moderate amplitude / positive mean (realistic loading)
cluster = 80 * np.exp(-0.01 * (amp_grid - 60) ** 2 - 0.002 * (mean_grid - 30) ** 2)
cycle_counts += np.random.poisson(lam=cluster)

df = pd.DataFrame({AMPLITUDE: amp_grid.flatten(), MEAN: mean_grid.flatten(), COUNT: cycle_counts.flatten()})

# Plot: reads only df and the constants above
tile_w = float(np.diff(np.sort(df[MEAN].unique())).min())
tile_h = float(np.diff(np.sort(df[AMPLITUDE].unique())).min())

# Zero-count bins are drawn separately so they never read as "few cycles"
df_nonzero = df[df[COUNT] > 0].copy()
df_nonzero[LOG_COUNT] = np.log10(df_nonzero[COUNT])

plot = (
    ggplot()
    # Layer 1: page-colored, outlined tiles for every bin; zero-count bins show only this
    + geom_tile(
        data=df,
        mapping=aes(x=MEAN, y=AMPLITUDE),
        fill=PAGE_BG,
        color=INK_SOFT,
        size=0.1,
        width=tile_w,
        height=tile_h,
        alpha=0.4,
    )
    # Layer 2: Imprint sequential ramp for counted bins
    + geom_tile(
        data=df_nonzero,
        mapping=aes(x=MEAN, y=AMPLITUDE, fill=LOG_COUNT),
        color=PAGE_BG,
        size=0.1,
        width=tile_w,
        height=tile_h,
    )
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS],
        values=[p for p, _ in SEQ_FIELDS],
        name="Cycle Count\n(log₁₀)",
        limits=(0, df_nonzero[LOG_COUNT].max()),
    )
    # Stepped colorbar with discrete rectangles
    + guides(fill=guide_colorbar(nbin=8, display="rectangles", draw_ulim=True, draw_llim=True))
    # Highlight the secondary vibration-loading cluster
    + annotate(
        "rect",
        xmin=CLUSTER_MEAN - CLUSTER_HALF_WIDTH,
        xmax=CLUSTER_MEAN + CLUSTER_HALF_WIDTH,
        ymin=CLUSTER_AMPLITUDE - CLUSTER_HALF_WIDTH,
        ymax=CLUSTER_AMPLITUDE + CLUSTER_HALF_WIDTH,
        fill=ANYPLOT_AMBER,
        color=ANYPLOT_AMBER,
        size=0.8,
        linetype="dashed",
        alpha=0.08,
    )
    + annotate(
        "text",
        x=CLUSTER_MEAN + CLUSTER_HALF_WIDTH + 2,
        y=CLUSTER_AMPLITUDE,
        label="Vibration\ncluster",
        color=INK,
        size=6,
        ha="left",
        fontweight="bold",
    )
    # coord_fixed: square cells for the equal amplitude/mean-stress bin widths
    + coord_fixed(ratio=1)
    + scale_x_continuous(expand=(0, 2))
    + scale_y_continuous(expand=(0, 2))
    + labs(x=MEAN, y=AMPLITUDE, title="heatmap-rainflow · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        text=element_text(family="sans-serif"),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"b": 10}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 8}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 8}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_key_height=120,
        legend_key_width=18,
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.05,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
