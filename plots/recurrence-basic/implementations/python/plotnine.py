"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: plotnine 0.15.5 | Python 3.13.13
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_equal,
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
from scipy.spatial.distance import cdist


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (categorical reference; the plot uses the sequential ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq (marks stops): colored tiles sitting on the page
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 2  # embedding delay in time steps

# Columns: set these to your table's column names
TIME = "Time index"  # role: time
VALUE = "State value"  # role: value
THRESHOLD = "Threshold"  # role: threshold
DISTANCE = "Euclidean distance"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
n_steps = 200
r = 3.82
x = np.zeros(n_steps)
x[0] = 0.1
for i in range(1, n_steps):
    x[i] = r * x[i - 1] * (1 - x[i - 1])
df = pd.DataFrame({TIME: np.arange(n_steps), VALUE: x, THRESHOLD: 0.12})  # distance below which two states recur

# Plot: time-delay embedding, pairwise distances, recurrent pairs below the threshold
series = df[VALUE].to_numpy()
threshold = df[THRESHOLD].iloc[0]
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.array([series[i * DELAY : i * DELAY + n_embedded] for i in range(EMBEDDING_DIM)]).T
distance_matrix = cdist(embedded, embedded, metric="euclidean")
row_idx, col_idx = np.where(distance_matrix < threshold)
pairs = pd.DataFrame({"Time_i": row_idx, "Time_j": col_idx, DISTANCE: distance_matrix[row_idx, col_idx]})

plot = (
    ggplot(pairs, aes(x="Time_i", y="Time_j", fill=DISTANCE))
    + geom_tile(width=1.1, height=1.1)
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        limits=(0, threshold),
        breaks=np.linspace(0, threshold, 4),
        labels=lambda v: [f"{b:.2f}" for b in v],
    )
    + guides(fill=guide_colorbar(nbin=200))
    + scale_x_continuous(name=f"{TIME} (embedded state)", expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
    + scale_y_continuous(name=f"{TIME} (embedded state)", expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
    + coord_equal(ratio=1)
    + labs(
        title="recurrence-basic · python · plotnine · anyplot.ai",
        subtitle="Diagonal lines → determinism  ·  Dense blocks → regime changes",
    )
    + theme_minimal(base_size=8, base_family="sans-serif")
    + theme(
        figure_size=(6, 6),
        text=element_text(color=INK),
        plot_title=element_text(size=12, ha="center", weight="bold", margin={"b": 4}),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT, margin={"b": 10}),
        axis_title_x=element_text(size=10, margin={"t": 8}),
        axis_title_y=element_text(size=10, margin={"r": 8}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_ticks_major=element_line(color=INK_SOFT, size=0.4),
        axis_ticks_length=3,
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=7, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None, size=0.3),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
