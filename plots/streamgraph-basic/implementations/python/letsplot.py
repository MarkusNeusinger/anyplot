"""anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave
from scipy.interpolate import make_interp_spline


LetsPlot.setup_html()  # noqa: F405

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per genre in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streams.csv")
np.random.seed(42)
n_months = 24
genres = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz"]
months = pd.date_range("2023-01-01", periods=n_months, freq="MS")
rows = []
for i, genre in enumerate(genres):
    base = 100 + 50 * np.sin(np.linspace(0, 4 * np.pi, n_months) + i * 0.7)
    trend = np.linspace(0, 25, n_months) * (1 if i % 2 == 0 else -0.6)
    noise = np.random.randn(n_months) * 8
    hours = np.clip(base + trend + noise, 25, None)
    rows.append(pd.DataFrame({MONTH: months, GENRE: genre, HOURS: hours}))
df = pd.concat(rows, ignore_index=True)

# Plot
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False, dropna=False)
table = table.interpolate(limit_direction="both")
genre_names = list(table.columns)
n_obs = len(table)
month_labels = table.index.strftime("%b '%y")

# Smooth each series with a cubic spline for flowing curves
n_interp = n_obs * 8
x_obs = np.arange(n_obs, dtype=float)
x_smooth = np.linspace(0, n_obs - 1, n_interp)
degree = min(3, n_obs - 1)
smooth = np.column_stack(
    [np.clip(make_interp_spline(x_obs, table[g].to_numpy(), k=degree)(x_smooth), 10, None) for g in genre_names]
)

# Symmetric (silhouette) baseline: every stack is centered on zero
upper = np.cumsum(smooth, axis=1) - smooth.sum(axis=1, keepdims=True) / 2
lower = upper - smooth
ribbons = pd.DataFrame(
    {
        "x": np.repeat(x_smooth, len(genre_names)),
        GENRE: np.tile(genre_names, n_interp),
        "ymin": lower.ravel(),
        "ymax": upper.ravel(),
        HOURS: smooth.ravel().round(0),
        MONTH: np.repeat(month_labels[np.rint(x_smooth).astype(int)], len(genre_names)),
    }
)

tick_pos = sorted({*range(0, n_obs, 6), n_obs - 1})
anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major_x=element_line(color=RULE, size=0.4, linetype="dashed"),  # noqa: F405
    panel_grid_major_y=element_blank(),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    axis_text_y=element_blank(),  # noqa: F405
    axis_ticks_y=element_blank(),  # noqa: F405
    axis_tooltip=element_blank(),  # noqa: F405
    axis_line=element_line(color=INK_SOFT),  # noqa: F405
    plot_title=element_text(color=INK, size=16, face="bold"),  # noqa: F405
    plot_subtitle=element_text(color=INK_SOFT, size=11),  # noqa: F405
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
    legend_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    legend_title=element_text(color=INK, size=11),  # noqa: F405
)

# Hover tooltips (HTML export): genre, month and hours per ribbon slice
tooltips = (  # noqa: F405
    layer_tooltips()  # noqa: F405
    .disable_splitting()
    .line(f"@{{{GENRE}}}, @{{{MONTH}}}, @{{{HOURS}}}")
)

plot = (
    ggplot(ribbons, aes(x="x", fill=GENRE))  # noqa: F405
    + geom_ribbon(aes(ymin="ymin", ymax="ymax"), alpha=0.9, color=PAGE_BG, size=0.6, tooltips=tooltips)  # noqa: F405
    + scale_fill_manual(values=IMPRINT_PALETTE)  # noqa: F405
    + scale_x_continuous(breaks=tick_pos, labels=[month_labels[p] for p in tick_pos])  # noqa: F405
    + labs(  # noqa: F405
        x=MONTH,
        y=f"{HOURS} (layer thickness)",
        title="streamgraph-basic · python · letsplot · anyplot.ai",
        subtitle=f"Monthly streaming hours by genre, {table.index.year.min()}-{table.index.year.max()}",
    )
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + anyplot_theme
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, filename=f"plot-{THEME}.html", path=".")
