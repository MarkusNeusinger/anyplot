"""anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: letsplot 4.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: the diverging ramp takes the red (position 5) and blue (position 3) poles
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SATURATED = (
    0.8 if THEME == "light" else 0.0
)  # |value| above this is dark enough for white cell text (every cell on the dark page)

# Columns: set these to your table's column names
COLUMN = "Column sector"  # role: x
ROW = "Row sector"  # role: y
CORRELATION = "Correlation"  # role: value

# Data: replace this block with your own long table, for example df = pd.read_csv("matrix.csv")
np.random.seed(42)
sectors = ["Tech", "Finance", "Healthcare", "Energy", "Consumer", "Industrial", "Materials", "Utilities"]
base_corr = np.random.uniform(-0.7, 0.85, (len(sectors), len(sectors)))
corr_matrix = (base_corr + base_corr.T) / 2
np.fill_diagonal(corr_matrix, 1.0)
corr_matrix = np.clip(corr_matrix, -1, 1)
df = pd.DataFrame(
    [
        {COLUMN: col_sector, ROW: row_sector, CORRELATION: corr_matrix[i, j]}
        for i, row_sector in enumerate(sectors)
        for j, col_sector in enumerate(sectors)
    ]
)

# Plot
# Keep the table's order on x and reverse it on y so the diagonal runs top-left to bottom-right
x_order = list(dict.fromkeys(df[COLUMN]))
y_order = list(dict.fromkeys(df[ROW]))[::-1]
df[COLUMN] = pd.Categorical(df[COLUMN], categories=x_order, ordered=True)
df[ROW] = pd.Categorical(df[ROW], categories=y_order, ordered=True)

# Cell text: 2 decimals; white on saturated cells, theme ink near the page-colored midpoint
df["label"] = df[CORRELATION].map(lambda v: f"{v:.2f}")
df["text_color"] = np.where(df[CORRELATION].abs() > SATURATED, "white", INK)

# Highlight the strongest off-diagonal pair, both mirrored cells
off_diag = df[df[COLUMN].astype(str) != df[ROW].astype(str)]
top_pair = off_diag.loc[off_diag[CORRELATION].abs().idxmax()]
top_x, top_y = str(top_pair[COLUMN]), str(top_pair[ROW])
highlight = df[
    ((df[COLUMN].astype(str) == top_x) & (df[ROW].astype(str) == top_y))
    | ((df[COLUMN].astype(str) == top_y) & (df[ROW].astype(str) == top_x))
]

plot = (
    ggplot(df, aes(x=COLUMN, y=ROW, fill=CORRELATION))
    + geom_tile(color=INK_SOFT, size=0.3)
    + geom_tile(data=highlight, color=INK, size=1.5)
    + geom_text(aes(label="label", color="text_color"), size=3.5, fontface="bold")
    + scale_color_identity()
    + scale_fill_gradient2(
        low=IMPRINT_PALETTE[4], mid=PAGE_BG, high=IMPRINT_PALETTE[2], midpoint=0, name=CORRELATION, limits=[-1, 1]
    )
    + labs(x="Sector", y="Sector", title="heatmap-annotated · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=16, color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_text_x=element_text(angle=45, hjust=1),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        panel_grid=element_blank(),
    )
    + ggsize(800, 450)
)

# Save PNG and HTML (scale 4x for 3200x1800)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
