"""anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove this script's own directory from sys.path to prevent it from
# shadowing the installed plotnine library when run as `python plotnine.py`.
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_point,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
CHECKER_ALT = "#EDEEE7" if THEME == "light" else ELEVATED_BG  # second shade of the decision-region checkerboard

# Imprint palette — received symbols use position 1 (brand green); ideal points use matte red (semantic: target reference)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RECEIVED_COLOR = IMPRINT_PALETTE[0]  # always the first series
IDEAL_COLOR = IMPRINT_PALETTE[4]  # matte red — ideal reference markers

# Constants
SNR_DB = 20  # signal-to-noise ratio the receiver is simulated at
RECEIVED_LABEL = "Received Symbols"
IDEAL_LABEL = "Ideal Points"
N_ERROR_VECTORS = 12  # received symbols that get an error vector to their ideal point

# Columns: set these to your table's column names
I_COL = "In-Phase (I)"  # role: i
Q_COL = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal In-Phase (I)"  # role: ideal_i
IDEAL_Q = "Ideal Quadrature (Q)"  # role: ideal_q
SERIES = "Series"  # role: extra

# Data: replace this block with your own table of received symbols, for example df = pd.read_csv("symbols.csv")
np.random.seed(42)
levels = [-3, -1, 1, 3]
grid_i = np.array([i for i in levels for _ in levels])
grid_q = np.array([q for _ in levels for q in levels])
n_symbols = 1000
noise_std = np.sqrt(np.mean(grid_i**2 + grid_q**2) / (2 * 10 ** (SNR_DB / 10)))
symbol_index = np.random.randint(0, 16, size=n_symbols)
df = pd.DataFrame(
    {
        I_COL: grid_i[symbol_index] + np.random.normal(0, noise_std, n_symbols),
        Q_COL: grid_q[symbol_index] + np.random.normal(0, noise_std, n_symbols),
        IDEAL_I: grid_i[symbol_index],
        IDEAL_Q: grid_q[symbol_index],
    }
)

# Plot: reads only df and the constants above
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates().rename(columns={IDEAL_I: I_COL, IDEAL_Q: Q_COL})
received = df[[I_COL, Q_COL]]
received_plot = received.assign(SERIES_TMP=RECEIVED_LABEL).rename(columns={"SERIES_TMP": SERIES})
ideal_plot = ideal.assign(SERIES_TMP=IDEAL_LABEL).rename(columns={"SERIES_TMP": SERIES})

# EVM: RMS error vector relative to the RMS power of the ideal constellation
avg_power = np.mean(ideal[I_COL] ** 2 + ideal[Q_COL] ** 2)
err_i = df[I_COL] - df[IDEAL_I]
err_q = df[Q_COL] - df[IDEAL_Q]
evm = np.sqrt(np.mean(err_i**2 + err_q**2)) / np.sqrt(avg_power) * 100

# Decision regions: boundaries midway between neighboring ideal levels, checkerboard shading
ideal_levels = np.sort(ideal[I_COL].unique())
reach = ideal_levels.max() + (ideal_levels[1] - ideal_levels[0]) * 0.75
boundaries = (ideal_levels[:-1] + ideal_levels[1:]) / 2
edges = np.concatenate([[-reach], boundaries, [reach]])
cells = [(ri, ci) for ri in range(len(edges) - 1) for ci in range(len(edges) - 1)]
cell_shade = [PAGE_BG if (ri + ci) % 2 == 0 else CHECKER_ALT for ri, ci in cells]

# Error vectors for a random sample of received symbols
sample = np.random.default_rng(42).choice(len(df), size=N_ERROR_VECTORS, replace=False)

title = "scatter-constellation-diagram · python · plotnine · anyplot.ai"
ticks = sorted({*ideal_levels, 0})
label_x = reach * 0.933
color_map = {RECEIVED_LABEL: RECEIVED_COLOR, IDEAL_LABEL: IDEAL_COLOR}

plot = (
    ggplot(received_plot, aes(x=I_COL, y=Q_COL))
    # Decision region shading
    + annotate(
        "rect",
        xmin=[edges[ri] for ri, _ in cells],
        xmax=[edges[ri + 1] for ri, _ in cells],
        ymin=[edges[ci] for _, ci in cells],
        ymax=[edges[ci + 1] for _, ci in cells],
        fill=cell_shade,
        alpha=0.8,
    )
    # Decision boundary lines
    + geom_vline(xintercept=boundaries, linetype="dashed", color=INK_SOFT, size=0.5, show_legend=False)
    + geom_hline(yintercept=boundaries, linetype="dashed", color=INK_SOFT, size=0.5, show_legend=False)
    # Received symbols
    + geom_point(aes(color=SERIES), alpha=0.4, size=3.5)
    # Error vectors connect each sampled received symbol to its ideal point
    + annotate(
        "segment",
        x=df[IDEAL_I].to_numpy()[sample],
        y=df[IDEAL_Q].to_numpy()[sample],
        xend=df[I_COL].to_numpy()[sample],
        yend=df[Q_COL].to_numpy()[sample],
        color=IDEAL_COLOR,
        alpha=0.75,
        size=0.9,
    )
    # Ideal constellation points (X markers)
    + geom_point(data=ideal_plot, mapping=aes(color=SERIES), shape="X", stroke=1.5, alpha=1.0, size=6.0)
    + scale_color_manual(values=color_map)
    + guides(color=guide_legend(override_aes={"shape": ["o", "X"], "size": [3.5, 6.0], "alpha": [0.7, 1.0]}))
    # Tick positions at constellation coordinate values
    + scale_x_continuous(breaks=ticks, minor_breaks=[])
    + scale_y_continuous(breaks=ticks, minor_breaks=[])
    # EVM and SNR annotations
    + annotate(
        "text", x=label_x, y=-reach * 0.865, label=f"EVM = {evm:.1f}%", size=9, ha="right", color=INK, fontweight="bold"
    )
    + annotate(
        "text",
        x=label_x,
        y=-reach * 0.945,
        label=f"SNR = {SNR_DB} dB  ·  {len(df)} symbols",
        size=7.5,
        ha="right",
        color=INK_SOFT,
    )
    + coord_fixed(ratio=1, xlim=(-reach, reach), ylim=(-reach, reach))
    + labs(x=I_COL, y=Q_COL, title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=9, weight="bold", ha="center", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_margin=3,
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_blank(),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
