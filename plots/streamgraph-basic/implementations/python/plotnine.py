"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Created: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_ribbon,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)
from scipy.interpolate import make_interp_spline


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streaming.csv")
np.random.seed(42)
months = pd.date_range("2023-01-01", periods=24, freq="MS")
genres = ["Pop", "Hip-Hop", "Electronic", "Rock", "Jazz"]
rows = []
for i, genre in enumerate(genres):
    base = 100 + i * 20
    trend = np.sin(np.linspace(0, 4 * np.pi, len(months)) + i) * 30
    noise = np.random.randn(len(months)) * 10
    rows.append(pd.DataFrame({MONTH: months, GENRE: genre, HOURS: np.maximum(base + trend + noise, 20)}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False, dropna=False)
# A gap in a layer is bridged by its neighbours, so the stack stays continuous
table = table.interpolate(limit_direction="both")
degree = min(3, len(table) - 1)
groups = table.columns.tolist()
n_months = len(table)
month_idx = np.arange(n_months)
values_matrix = table.to_numpy()
baseline = -values_matrix.sum(axis=1) / 2

# Stack the layers on a symmetric baseline: each layer's thickness is its value
edges = np.column_stack([baseline, baseline[:, None] + np.cumsum(values_matrix, axis=1)])

# Upsample onto a fine grid with a cubic B-spline for the organic, flowing
# streamgraph curve the spec requires (geom_ribbon otherwise draws straight
# segments between the monthly points).
months_fine = np.linspace(0, n_months - 1, 10 * n_months)
frames = []
for i, genre in enumerate(groups):
    frames.append(
        pd.DataFrame(
            {
                "month": months_fine,
                "genre": genre,
                "ymin": make_interp_spline(month_idx, edges[:, i], k=degree)(months_fine),
                "ymax": make_interp_spline(month_idx, edges[:, i + 1], k=degree)(months_fine),
            }
        )
    )
df_plot = pd.concat(frames, ignore_index=True)

tick_idx = month_idx[::6]
tick_labels = table.index[tick_idx].strftime("%b '%y").tolist()

title = "streamgraph-basic · python · plotnine · anyplot.ai"

# Style
anyplot_theme = theme(
    figure_size=(8, 4.5),
    text=element_text(size=7),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_text_y=element_blank(),
    plot_title=element_text(size=12, color=INK),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_text(size=9, color=INK),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_border=element_blank(),
    panel_grid=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
    legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
)

plot = (
    ggplot(df_plot, aes(x="month", ymin="ymin", ymax="ymax", fill="genre"))
    + geom_ribbon(alpha=0.9)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=groups)
    + scale_x_continuous(breaks=tick_idx.tolist(), labels=tick_labels, expand=(0.01, 0))
    + labs(x=MONTH, y=f"{HOURS} (layer thickness)", title=title, fill=GENRE)
    + theme_minimal()
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
