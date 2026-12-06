""" anyplot.ai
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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp, marks stops: the recurrent tiles sit on the bare page, so even the
# pairs nearest the threshold keep 3:1 against it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
EMBED_DIM = 3  # time-delay embedding dimension (Takens)
EMBED_DELAY = 2  # embedding delay, in time steps

# Columns: set these to your table's column names
TIME = "Time index"  # role: time
VALUE = "Logistic map state x"  # role: value
THRESHOLD = "Threshold ε"  # role: threshold

# Data: logistic map near the onset of chaos (r = 3.82), one row per time step; the threshold is a
# parameter, the same on every row. Replace this block with your own table, for example
# df = pd.read_csv("series.csv")
r = 3.82
x = np.zeros(200)
x[0] = 0.1
for i in range(1, len(x)):
    x[i] = r * x[i - 1] * (1 - x[i - 1])
df = pd.DataFrame({TIME: np.arange(len(x)), VALUE: x, THRESHOLD: 0.12})

# Plot: reads only df and the constants above
series = df.sort_values(TIME)
times = series[TIME].to_numpy(dtype=float, na_value=np.nan)
values = series[VALUE].to_numpy(dtype=float, na_value=np.nan)
epsilon = float(series[THRESHOLD].dropna().iloc[0])

# Time-delay embedding: state k is (v[k], v[k + delay], ...), placed at the time of its first sample
n_embedded = len(values) - (EMBED_DIM - 1) * EMBED_DELAY
embedded = np.column_stack([values[k * EMBED_DELAY : k * EMBED_DELAY + n_embedded] for k in range(EMBED_DIM)])
distance = cdist(embedded, embedded, metric="euclidean")
row, col = np.nonzero(distance < epsilon)
pairs = pd.DataFrame({"t_i": times[row], "t_j": times[col], "distance": distance[row, col]})

# Tiles one time step wide, slightly oversized so no hairline gaps show between neighbours
cell = 1.1 * float(np.nanmedian(np.diff(times)))
distance_breaks = np.linspace(0, epsilon, 5)

# Closest pairs take the ramp's high end, so the main diagonal stands out most in both themes
plot = (
    ggplot(pairs, aes(x="t_i", y="t_j", fill="distance"))
    + geom_tile(width=cell, height=cell)
    + scale_fill_gradientn(
        colors=[c for _, c in reversed(SEQ_MARKS)],
        values=[1 - p for p, _ in reversed(SEQ_MARKS)],
        limits=(0, epsilon),
        breaks=distance_breaks,
        labels=[f"{b:.3g}" for b in distance_breaks],
    )
    + guides(fill=guide_colorbar(nbin=200))
    + scale_x_continuous(expand=(0.01, 0))
    + scale_y_continuous(expand=(0.01, 0))
    + coord_equal(ratio=1)
    + labs(
        x=TIME,
        y=TIME,
        fill="Euclidean\ndistance",
        title="recurrence-basic · python · plotnine · anyplot.ai",
        subtitle=f"{VALUE}  ·  embedding m = {EMBED_DIM}, τ = {EMBED_DELAY}  ·  threshold ε = {epsilon:g}",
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
        legend_text=element_text(size=8, color=INK_SOFT),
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
