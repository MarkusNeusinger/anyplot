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

# Imprint sequential ramp for filled cells (fields), low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBEDDING_DIM = 3  # Takens time-delay embedding dimension
DELAY = 2  # embedding delay in time steps

# Columns: set these to your table's column names
TIME = "Time index"  # role: time
STATE = "State (logistic map x)"  # role: value
THRESHOLD = "Distance threshold"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
# Logistic map near the onset of chaos (r = 3.82)
n_steps = 200
x = np.zeros(n_steps)
x[0] = 0.1
for i in range(1, n_steps):
    x[i] = 3.82 * x[i - 1] * (1 - x[i - 1])
# States closer than the threshold count as recurrent
df = pd.DataFrame({TIME: np.arange(n_steps), STATE: x, THRESHOLD: 0.12})

# Plot: reads only df and the constants above
series = df[STATE].to_numpy()
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.array([series[k * DELAY : k * DELAY + n_embedded] for k in range(EMBEDDING_DIM)]).T
threshold = float(df[THRESHOLD].iloc[0])
distance_matrix = cdist(embedded, embedded, metric="euclidean")

row_idx, col_idx = np.where(distance_matrix < threshold)
pairs = pd.DataFrame({"Time i": row_idx, "Time j": col_idx, "Distance": distance_matrix[row_idx, col_idx]})

plot = (
    ggplot(pairs, aes(x="Time i", y="Time j", fill="Distance"))
    + geom_tile(width=1.1, height=1.1)
    # Smallest distances (the main diagonal) take the high-contrast end of the ramp
    + scale_fill_gradientn(
        colors=[c for _, c in reversed(SEQ_FIELDS)],
        values=[1 - p for p, _ in reversed(SEQ_FIELDS)],
        name="Euclidean\ndistance",
        limits=(0, threshold),
    )
    + guides(fill=guide_colorbar(nbin=200))
    + scale_x_continuous(name=f"{TIME} (embedded state)", expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
    + scale_y_continuous(name=f"{TIME} (embedded state)", expand=(0.01, 0), breaks=range(0, n_embedded + 1, 40))
    + coord_equal(ratio=1)
    + labs(title="recurrence-basic · python · plotnine · anyplot.ai")
    + theme_minimal(base_size=8, base_family="sans-serif")
    + theme(
        figure_size=(6, 6),
        text=element_text(color=INK),
        plot_title=element_text(size=12, ha="center", weight="bold", margin={"b": 10}),
        axis_title_x=element_text(size=10, margin={"t": 8}),
        axis_title_y=element_text(size=10, margin={"r": 8}),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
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
