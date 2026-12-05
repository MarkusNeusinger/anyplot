"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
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

# imprint_seq (fields): colored cells fill the plot
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens embedding dimension
DELAY = 2  # embedding delay in time steps

# Column constants
TIME = "Time index (logistic map iterate)"  # role: time
VALUE = "State x"  # role: value
THRESHOLD = "Threshold"  # role: threshold
TIME_J = "Time index (paired)"  # role: extra
DISTANCE = "Euclidean\ndistance"  # role: extra

# Data: logistic map near the onset of chaos (r = 3.82); replace with your own table, e.g. pd.read_csv("series.csv")
n_steps = 200
r = 3.82
x = np.zeros(n_steps)
x[0] = 0.1
for i in range(1, n_steps):
    x[i] = r * x[i - 1] * (1 - x[i - 1])
df = pd.DataFrame({TIME: np.arange(n_steps), VALUE: x, THRESHOLD: 0.12})

# Plot
# Time-delay embedding, then Euclidean distances between all embedded states
series = df[VALUE].to_numpy()
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.array([series[k * DELAY : k * DELAY + n_embedded] for k in range(EMBEDDING_DIM)]).T
distance_matrix = cdist(embedded, embedded, metric="euclidean")
threshold = df[THRESHOLD].iloc[0]

row_idx, col_idx = np.where(distance_matrix < threshold)
pairs = pd.DataFrame({TIME: row_idx, TIME_J: col_idx, DISTANCE: distance_matrix[row_idx, col_idx]})

plot = (
    ggplot(pairs, aes(x=TIME, y=TIME_J, fill=DISTANCE))
    + geom_tile(width=1.1, height=1.1)
    # reversed ramp: the smallest distances (main diagonal) take the strongest tone
    + scale_fill_gradientn(
        colors=[c for _, c in SEQ_FIELDS][::-1],
        values=[1 - p for p, _ in SEQ_FIELDS][::-1],
        limits=(0, threshold),
        breaks=np.linspace(0, threshold, 4),
        labels=lambda b: [f"{v:.2f}" for v in b],
    )
    + guides(fill=guide_colorbar(nbin=200))
    + scale_x_continuous(expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
    + scale_y_continuous(name=TIME, expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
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
